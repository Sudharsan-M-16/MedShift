# Hints to open after your first attempt

- For the parser, make the delimiter explicit and use exact token equality.
- For threshold ties, count all scores equal to the boundary as accepted.
- For numeric BCE, express softplus using max(z,0) and log1p(exp(−abs(z))).
- For bootstrap, sample keys first, then select complete groups with multiplicity.
- For drift, use NIH test stratum fractions as weights and calibration strata as rates.
- For the tensor trace, compare numerical signs before and after division by a positive temperature.
- For external claims, distinguish row and image counts from predictive evidence.
