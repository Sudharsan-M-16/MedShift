# Download the NIH Clinical Center release from its public Kaggle dataset.
$ErrorActionPreference = 'Stop'
$target = Join-Path $PSScriptRoot '../data/nih'
[IO.Directory]::CreateDirectory($target) | Out-Null
$archive = Join-Path $target 'release.zip'
if (Test-Path -LiteralPath $archive) { return }
$partial = "$archive.part"
$url = 'https://www.kaggle.com/api/v1/datasets/download/nih-chest-xrays/data'
$complete = $false
if (Test-Path -LiteralPath $partial) {
    uv run --locked python -c "import sys,zipfile; sys.exit(0 if zipfile.is_zipfile(sys.argv[1]) else 1)" $partial
    $complete = $LASTEXITCODE -eq 0
}
if (!$complete) {
    curl.exe --fail --location --show-error --retry 3 --continue-at - --output $partial $url
    if ($LASTEXITCODE -ne 0) { throw 'Download interrupted. Rerun this script to resume.' }
}
# Verify the release central directory and required metadata before publishing.
uv run --locked python -c "import sys,zipfile; z=zipfile.ZipFile(sys.argv[1]); names=z.namelist(); assert any(n.endswith('test_list.txt') for n in names) and any('Data_Entry_2017' in n for n in names)" $partial
if ($LASTEXITCODE -ne 0) { throw 'NIH release archive verification failed.' }
Move-Item -LiteralPath $partial -Destination $archive

