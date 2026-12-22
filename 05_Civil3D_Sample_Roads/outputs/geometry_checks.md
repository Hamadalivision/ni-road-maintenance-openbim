# Geometry checks (70 overlay samples)

Median factor by road type.

|                                          |    dual |   motorway |   roundabout_slip |   single |   pooled |
|:-----------------------------------------|--------:|-----------:|------------------:|---------:|---------:|
| base                                     |   1.1   |      1.104 |             1.212 |    1.149 |    1.132 |
| no floor                                 |   1.117 |      1.113 |             1.247 |    1.227 |    1.171 |
| null 2.0%                                |   1.004 |      1.003 |             1.004 |    1.03  |    1.006 |
| null 2.0% raw                            |   1.017 |      1.01  |             1.013 |    1.084 |    1.021 |
| null 2.5%                                |   1     |      1     |             1     |    1     |    1     |
| null 2.5% raw                            |   1.001 |      1     |             1     |    1.024 |    1.003 |
| null 3.0%                                |   1.003 |      1.002 |             1     |    1.006 |    1.003 |
| null 3.0% raw                            |   1.011 |      1.008 |             1.005 |    1.028 |    1.013 |
| truth                                    |   1.078 |      1.108 |             1.176 |    1.194 |    1.129 |
| recovered                                |   1.068 |      1.101 |             1.159 |    1.13  |    1.115 |
| recovered raw                            |   1.079 |      1.108 |             1.177 |    1.203 |    1.142 |
| tilt -0.50%                              |   1.123 |      1.275 |             1.28  |    1.165 |    1.165 |
| tilt -0.25%                              |   1.103 |      1.169 |             1.245 |    1.165 |    1.149 |
| tilt +0.25%                              |   1.106 |      1.072 |             1.183 |    1.148 |    1.125 |
| tilt +0.50%                              |   1.119 |      1.061 |             1.159 |    1.156 |    1.141 |
| superelevation cap 5%                    |   1.101 |      1.105 |             1.213 |    1.151 |    1.135 |
| 51 m smoothing                           |   1.063 |      1.092 |             1.172 |    1.129 |    1.091 |
| crown averaged over 1 m                  | nan     |    nan     |           nan     |    1     |    1     |
| crown averaged over 2 m                  | nan     |    nan     |           nan     |    1     |    1     |
| cover >= 85% (n = 44)                    |   1.086 |      1.104 |             1.122 |    1.152 |    1.141 |
| roundabouts and slips on A roads (n = 3) | nan     |    nan     |             1.356 |  nan     |  nan     |

Known-truth test, recovered minus true: median -0.011, IQR -0.041 to -0.006; without the floor +0.003.
LiDAR cover: median 96.3%, minimum 31.4%, 22 samples below 80%.
