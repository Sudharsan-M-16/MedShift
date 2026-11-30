"""Training, checkpoint recovery and deterministic/MC inference."""

import gc
import random
import time

import numpy as np
import pandas as pd
import torch
from PIL import Image
from sklearn.metrics import average_precision_score
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision.models import DenseNet121_Weights, densenet121
from torchvision.transforms import Compose, Grayscale, Normalize, ToTensor

from .io import atomic, manifest, save_csv, signature


class Radiographs(Dataset):
    def __init__(self, rows, root):
        self.paths = rows.path.tolist()
        self.labels = torch.tensor(rows.label.to_numpy(), dtype=torch.float32)
        self.root = root
        self.transform = Compose(
            [
                Grayscale(3),
                ToTensor(),
                Normalize((0.485, 0.456, 0.406), (0.229, 0.224, 0.225)),
            ]
        )

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, index):
        with Image.open(self.root / self.paths[index]) as img:
            return self.transform(img), self.labels[index]


class Classifier(nn.Module):
    def __init__(self, cfg, pretrained=False):
        super().__init__()
        if cfg["synthetic"]:
            self.encoder = nn.Sequential(
                nn.Conv2d(3, 8, 3, padding=1),
                nn.BatchNorm2d(8),
                nn.ReLU(),
                nn.AdaptiveAvgPool2d((2, 2)),
                nn.Flatten(),
            )
            width = 32
        else:
            self.encoder = densenet121(
                weights=DenseNet121_Weights.DEFAULT if pretrained else None
            )
            width = self.encoder.classifier.in_features
            self.encoder.classifier = nn.Identity()
        self.dropout = nn.Dropout(cfg["dropout"])
        self.head = nn.Linear(width, 1)

    def forward(self, images):
        return self.head(self.dropout(self.encoder(images))).flatten()


def device_for(cfg):
    return torch.device(
        "cuda" if not cfg["synthetic"] and torch.cuda.is_available() else "cpu"
    )


def seed_all(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True


def loader(cfg, rows, batch, shuffle=False):
    return DataLoader(
        Radiographs(rows, cfg["output"]), batch_size=batch, shuffle=shuffle
    )


def batch_outputs(model, images, passes):
    features = model.encoder(images)
    logits = model.head(features).flatten()
    spread = torch.zeros_like(logits)
    if passes:
        model.dropout.train()
        try:
            draws = torch.stack(
                [
                    model.head(model.dropout(features)).flatten().sigmoid()
                    for _ in range(passes)
                ]
            )
            spread = draws.std(dim=0, unbiased=False)
        finally:
            model.dropout.eval()
    return logits, spread


@torch.inference_mode()
def predict(cfg, model, rows, batch, passes=0):
    model.eval()
    device = next(model.parameters()).device
    chunks = []
    for images, _ in loader(cfg, rows, batch):
        logits, spread = batch_outputs(model, images.to(device), passes)
        chunks.append(torch.stack([logits, spread], dim=1).cpu().numpy())
    result = rows[["image", "patient", "label", "view"]].reset_index(drop=True).copy()
    result[["logit", "mc_std"]] = np.concatenate(chunks)
    return result


def train_epoch(cfg, model, optimizer, scaler, rows, batch, device):
    model.train()
    optimizer.zero_grad(set_to_none=True)
    seen = 0
    total = 0.0
    for images, labels in loader(cfg, rows, batch, shuffle=True):
        window = min(cfg["batch"], len(rows) - (seen // cfg["batch"]) * cfg["batch"])
        with torch.autocast(device.type, enabled=device.type == "cuda"):
            logits = model(images.to(device))
            loss = nn.functional.binary_cross_entropy_with_logits(
                logits, labels.to(device), reduction="sum"
            )
        scaler.scale(loss / window).backward()
        total += loss.detach().item()
        seen += len(labels)
        if seen % cfg["batch"] == 0 or seen == len(rows):
            scaler.step(optimizer)
            scaler.update()
            optimizer.zero_grad(set_to_none=True)
    return total / seen


def fit(cfg, seed, pilot=False, epoch_limit=None):
    root = cfg["output"] / ("pilot" if pilot else str(seed))
    root.mkdir(parents=True, exist_ok=True)
    rows = manifest(cfg)
    train_rows, valid = rows[rows.split == "train"], rows[rows.split == "validation"]
    if pilot:
        train_rows = train_rows.groupby("label", group_keys=False).sample(
            n=8, random_state=seed
        )
        valid = train_rows
    latest = root / "last.pt"
    device = device_for(cfg)
    key = signature(cfg)
    batch = cfg["batch"]
    while True:
        try:
            return fit_attempt(
                cfg,
                seed,
                root,
                latest,
                key,
                device,
                train_rows,
                valid,
                batch,
                pilot,
                epoch_limit,
            )
        except torch.OutOfMemoryError:
            if batch <= 1 or device.type != "cuda":
                raise
        batch //= 2
        gc.collect()
        torch.cuda.empty_cache()
        print(
            f"Retrying from last completed epoch with physical batch {batch}",
            flush=True,
        )


def fit_attempt(
    cfg, seed, root, latest, key, device, train_rows, valid, batch, pilot, epoch_limit
):
    seed_all(seed)
    state = (
        torch.load(latest, map_location="cpu", weights_only=True)
        if latest.exists()
        else None
    )
    if state and state["signature"] != key:
        raise ValueError(
            "Training configuration or cohort changed. Choose a fresh output directory."
        )
    model = Classifier(cfg, pretrained=not state and not cfg["synthetic"]).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=cfg["lr"])
    scaler = torch.amp.GradScaler(device.type, enabled=device.type == "cuda")
    history, best, wait = [], -1.0, 0
    if state:
        model.load_state_dict(state["model"])
        optimizer.load_state_dict(state["optimizer"])
        scaler.load_state_dict(state["scaler"])
        history, best, wait = state["history"], state["best"], state["wait"]
        batch = min(batch, state["batch"])
    end_epoch = 30 if pilot else cfg["epochs"]
    if epoch_limit is not None:
        end_epoch = min(end_epoch, epoch_limit)
    for epoch in range(len(history), end_epoch):
        if wait >= cfg["patience"] and not pilot:
            break
        seed_all(seed * 100 + epoch)
        start = time.monotonic()
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats()
        loss = train_epoch(cfg, model, optimizer, scaler, train_rows, batch, device)
        preds = predict(cfg, model, valid, batch)
        ap = float(average_precision_score(preds.label, preds.logit))
        record = {
            "epoch": epoch + 1,
            "loss": loss,
            "validation_ap": ap,
            "seconds": time.monotonic() - start,
            "peak_vram_bytes": torch.cuda.max_memory_allocated()
            if device.type == "cuda"
            else 0,
            "batch": batch,
        }
        history.append(record)
        print(seed, record, flush=True)
        if ap > best:
            best, wait = ap, 0
            atomic(
                root / "best.pt",
                lambda path, epoch=epoch: torch.save(
                    {
                        "model": model.state_dict(),
                        "signature": key,
                        "batch": batch,
                        "epoch": epoch + 1,
                        "seed": seed,
                    },
                    path,
                ),
            )
            save_csv(root / "validation.csv", preds)
        else:
            wait += 1
        checkpoint = {
            "model": model.state_dict(),
            "optimizer": optimizer.state_dict(),
            "scaler": scaler.state_dict(),
            "history": history,
            "best": best,
            "wait": wait,
            "signature": key,
            "batch": batch,
        }
        atomic(latest, lambda path, checkpoint=checkpoint: torch.save(checkpoint, path))
        save_csv(root / "history.csv", pd.DataFrame(history))
        if epoch_limit is not None and epoch + 1 >= epoch_limit:
            break
        if pilot and ap >= 0.99 and loss < 0.15:
            break
    if pilot and (best < 0.99 or history[-1]["loss"] >= 0.15):
        raise RuntimeError(
            "Tiny-cohort overfit check failed. Inspect pilot history before full training."
        )


def load_best(cfg, seed):
    checkpoint = torch.load(
        cfg["output"] / str(seed) / "best.pt", map_location="cpu", weights_only=True
    )
    if checkpoint["signature"] != signature(cfg):
        raise ValueError("Checkpoint and current configuration/NIH manifest differ")
    model = Classifier(cfg)
    model.load_state_dict(checkpoint["model"])
    return model.to(device_for(cfg)).eval(), checkpoint["batch"]
