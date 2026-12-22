# Review v2: milling and correlated-noise sensitivity (70 overlay samples, mid width, base rule)

Check: base-rule factor recomputed here vs published, max abs difference 0.058 (noise floor redrawn with a new seed).

## Geometry factor (overlay tonnes / length x width x depth), median by road type

|                                |   dual |   motorway |   roundabout_slip |   single |   all (median) | all (IQR)   |
|:-------------------------------|-------:|-----------:|------------------:|---------:|---------------:|:------------|
| factor | no milling (base)     |  1.119 |      1.114 |             1.249 |    1.187 |          1.141 | 1.097-1.227 |
| factor | milling up to 20 mm   |  1.057 |      1.054 |             1.139 |    1.089 |          1.076 | 1.035-1.131 |
| factor | milling up to 40 mm   |  1.03  |      1.028 |             1.071 |    1.035 |          1.034 | 1.015-1.072 |
| factor | cut = fill (balanced) |  1.031 |      1.029 |             1.062 |    1.048 |          1.038 | 1.024-1.060 |
| factor | corr floor 2 m        |  1.111 |      1.11  |             1.249 |    1.194 |          1.141 | 1.091-1.228 |
| factor | corr floor 5 m        |  1.119 |      1.114 |             1.249 |    1.209 |          1.162 | 1.097-1.247 |
| factor | corr floor 10 m       |  1.119 |      1.114 |             1.249 |    1.209 |          1.162 | 1.097-1.247 |

## Median planing depth (mm, average over the carriageway) and noise floors (mm)

|                                    |   median |
|:-----------------------------------|---------:|
| planing_mm | no milling (base)     |      0   |
| planing_mm | milling up to 20 mm   |     11.5 |
| planing_mm | milling up to 40 mm   |     27.4 |
| planing_mm | cut = fill (balanced) |      4.2 |
| floor_mm | iid                     |      0   |
| floor_mm | corr 2 m                |      0.7 |
| floor_mm | corr 5 m                |      0   |
| floor_mm | corr 10 m               |      0   |