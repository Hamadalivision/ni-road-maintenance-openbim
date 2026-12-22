# Fault tests of the IFC checks

120 tasks.

| Fault                            | Check            | Result   |
|:---------------------------------|:-----------------|:---------|
| None (correct model)             | IDS and position | passes   |
| Geometry factor below 1 (0.5)    | IDS              | caught   |
| Geometry factor missing          | IDS              | caught   |
| Negative asphalt mass            | IDS              | caught   |
| Unknown treatment name           | IDS              | caught   |
| Zero cost                        | IDS              | caught   |
| Carbon missing                   | IDS              | caught   |
| No maintenance tasks in the file | IDS              | caught   |
| One pavement moved by 500 m      | position         | caught   |
