# Sample sections for Civil 3D (Day 6)

Candidates (own location, 0.3-3.0 km, inside the three LiDAR areas): 178

| lidar_area             |   ('A', 'dual') |   ('A', 'roundabout_slip') |   ('A', 'single') |   ('B', 'roundabout_slip') |   ('B', 'single') |   ('C', 'single') |   ('M', 'motorway') |   ('M', 'roundabout_slip') |
|:-----------------------|----------------:|---------------------------:|------------------:|---------------------------:|------------------:|------------------:|--------------------:|---------------------------:|
| Ballymena              |              18 |                          1 |                14 |                          0 |                11 |                18 |                   4 |                          5 |
| Lough Neagh South West |               0 |                          1 |                 1 |                          0 |                 8 |                22 |                   0 |                          0 |
| Lurgan                 |              12 |                          2 |                15 |                          1 |                14 |                27 |                   3 |                          1 |

## Selected: 36 sections, 46.9 km

|                          |   Ballymena |   Lough Neagh South West |   Lurgan |
|:-------------------------|------------:|-------------------------:|---------:|
| ('A', 'dual')            |           4 |                        0 |        1 |
| ('A', 'roundabout_slip') |           1 |                        1 |        1 |
| ('A', 'single')          |           3 |                        1 |        4 |
| ('B', 'single')          |           4 |                        4 |        0 |
| ('C', 'single')          |           4 |                        4 |        0 |
| ('M', 'motorway')        |           3 |                        0 |        1 |

| lgd                                  |   n |
|:-------------------------------------|----:|
| Armagh City, Banbridge and Craigavon |  16 |
| Mid Ulster                           |   1 |
| Mid and East Antrim                  |  19 |

| sample_id   | SECTION_NAME                                                                    | CLASS   | type_group      | lidar_area             |   length_km |   width_mid | treat_resurf             |   simple_tonnes_resurf |
|:------------|:--------------------------------------------------------------------------------|:--------|:----------------|:-----------------------|------------:|------------:|:-------------------------|-----------------------:|
| S01         | 7020M0002_16 BALLYMENA BYPASS: TCM2B29 TO TCM2B28                               | M       | motorway        | Ballymena              |         1.1 |        10.6 | structural_overlay_100mm |                 2657.2 |
| S02         | 7020M0002_13 BALLYMENA BYPASS: TCM2A28 TO TCM2A29                               | M       | motorway        | Ballymena              |         1.1 |        10.6 | structural_overlay_100mm |                 2650.1 |
| S03         | 7020M0002_20 BALLYMENA BYPASS: TCM2B26 TO START OF A26                          | M       | motorway        | Ballymena              |         0.9 |        10.6 | structural_overlay_100mm |                 2277.3 |
| S04         | 7060M0001_42 MOTORWAY1: BOX B22 TO BOX B21                                      | M       | motorway        | Lurgan                 |         1.7 |        10.6 | structural_overlay_100mm |                 4293.8 |
| S05         | 7020A0026_35 LISNEVENAGH RD: VALLEY RD TO BALLEE RBT                            | A       | dual            | Ballymena              |         2.7 |         7.3 | structural_overlay_100mm |                 4680.3 |
| S06         | 7020A0042_41 PARKWAY1: A42 FAIRHILL RBT TO A42 GREENMOUNT RBT                   | A       | dual            | Ballymena              |         0.3 |         7.3 | structural_overlay_100mm |                  539   |
| S07         | 7020A0026_50 LARNE RD LK1: LARNE RD TO BALLYKEEL RBT                            | A       | dual            | Ballymena              |         0.3 |         7.3 | structural_overlay_100mm |                  594.7 |
| S08         | 7020A0042_23 RACEVIEW RD: ECOS RBT  TO END OF DUAL C'WAY [W]                    | A       | dual            | Ballymena              |         0.9 |         7.3 | structural_overlay_100mm |                 1469.7 |
| S09         | 7060A0003_42 LAKE RD2: A0003 41 RBT NO 4 TO A0003 44 RBT NO 3                   | A       | dual            | Lurgan                 |         0.5 |         7.3 | structural_overlay_100mm |                  927.8 |
| S10         | 7020A0026_76 LARNE RD RBT: LARNE RD LINK (48) TO LARNE RD LINK (48)             | A       | roundabout_slip | Ballymena              |         0.9 |         8   | structural_overlay_100mm |                 1623.1 |
| S11         | 7060A0004_01 BIRCHES RBT1: M0001 10 SLIP RD S E TO M0001 10 SLIP RD S E         | A       | roundabout_slip | Lough Neagh South West |         0.6 |         6   | structural_overlay_100mm |                  867.1 |
| S12         | 7060A0003_44 ROUNDABOUT 31: A0003 42 LAKE RD TO A0003 42 LAKE RD                | A       | roundabout_slip | Lurgan                 |         0.3 |         8   | structural_overlay_100mm |                  566.1 |
| S13         | 7020A0042_14 GALGORM RD1: B93 CULLYBACKEY RD LINK TO A42 GALGORM RBT            | A       | single          | Ballymena              |         2.9 |         7.3 | structural_overlay_100mm |                 4990.8 |
| S14         | 7020A0042_61 GALGORM RD2: A42 SOURHILL RBTS (94) TO DANS ROAD                   | A       | single          | Ballymena              |         0.6 |         7.3 | structural_overlay_100mm |                 1052.3 |
| S15         | 7020A0042_12 PORTGLENONE RD1: B93 GLEBE RD TO U2068 CHURCH STREET AHOGHILL      | A       | single          | Ballymena              |         0.3 |         7.3 | structural_overlay_100mm |                  534.8 |
| S16         | 7060A0004_02 DUNGANNON RD2: A0004 01 BIRCHES RBT TO C0165 02 DERRYKEERAN RD     | A       | single          | Lough Neagh South West |         1.9 |         7.3 | structural_overlay_100mm |                 3195.8 |
| S17         | 7060A0003_74 MILLENNIUM WAY: A0003 52 EDWARD ST TO U1405 01 MALCOLM RD          | A       | single          | Lurgan                 |         0.8 |         7.3 | structural_overlay_100mm |                 1355   |
| S18         | 7060A0076_14 QUEEN ST1: U1405 01 MALCOLM RD TO A0003_79 FLUSH PL                | A       | single          | Lurgan                 |         0.3 |         7.3 | structural_overlay_100mm |                  515.2 |
| S19         | 7060A0003_52 EDWARD ST1: B0002 23 FRANCIS ST TO A0003 53 CHURCH PL W            | A       | single          | Lurgan                 |         0.6 |         7.3 | structural_overlay_100mm |                  949.3 |
| S20         | 7060A0076_04 WILLIAM ST2: U1408 01 BROWNLOW TR TO A0003 53 CHURCH PL            | A       | single          | Lurgan                 |         0.3 |         7.3 | structural_overlay_100mm |                  593.3 |
| S21         | 7020B0098_02 GREENFIELD RD1: C48 WOODGREEN RD TO B53 FERNISKEY RD               | B       | single          | Ballymena              |         1.5 |         6.5 | resurfacing_40mm         |                  932.2 |
| S22         | 7020B0062_06 CULLYBACKEY RD: SAND RD TO OLD CULLBACKEY RD                       | B       | single          | Ballymena              |         2.2 |         6.5 | resurfacing_40mm         |                 1364.7 |
| S23         | 7020B0094_06 KNOCKAN RD: QUARRYTOWN RD TO RACEVIEW RD                           | B       | single          | Ballymena              |         2.6 |         6.5 | resurfacing_40mm         |                 1566.1 |
| S24         | 7020B0062_07 CULLYBACKEY RD2: U2028 OLD CULLBACKEY RD TO A26 NORTH RD           | B       | single          | Ballymena              |         0.8 |         6.5 | resurfacing_40mm         |                  461.9 |
| S25         | 7060B0028_06 ARDRESS RD1: C0167 03 DERRYGAVAD RD TO B0131 02 GGE RD             | B       | single          | Lough Neagh South West |         3   |         6.5 | resurfacing_40mm         |                 1804.4 |
| S26         | 7060B0028_04 SUMMERISLAND RD1: C0181 01 CLONMORE RD TO C0167 01 DERRYCREW RD    | B       | single          | Lough Neagh South West |         1.6 |         6.5 | resurfacing_40mm         |                 1002.2 |
| S27         | 7060B0196_03 CLONMAKATE RD1: C0160 01 COLUMBKILLE RD TO A0004 01 BIRCHES RBT    | B       | single          | Lough Neagh South West |         2.5 |         6.5 | resurfacing_40mm         |                 1517.9 |
| S28         | 7060B0131_15 BLACKISLAND RD1: TAMNAMORE RD B131 TO BLACKISLAND RD U1049         | B       | single          | Lough Neagh South West |         1.4 |         6.5 | resurfacing_40mm         |                  863.7 |
| S29         | 7020C0047_07 CROMKILL RD1: BALLEE RD WEST RBT TO A26 LISNEVENAGH RD             | C       | single          | Ballymena              |         2.2 |         5.5 | resurfacing_40mm         |                 1112.2 |
| S30         | 7020C0047_01 SOURHILL RD1: A42 GALGORM RD TO UR32 DANS RD                       | C       | single          | Ballymena              |         0.8 |         5.5 | resurfacing_40mm         |                  422.2 |
| S31         | 7020C0048_04 MAGHERALANE RD1: C48 MAINE RD TO U1046 MAGHERABEG RD               | C       | single          | Ballymena              |         2.1 |         5.5 | resurfacing_40mm         |                 1087.8 |
| S32         | 7020C0064_01 CREBILLY RD1: A36 LARNE RD TO BRIDGE OVER M2  BALLYMENA            | C       | single          | Ballymena              |         0.9 |         5.5 | resurfacing_40mm         |                  474.6 |
| S33         | 7060C0167_07 DERRYCOR RD1: SECTION BOUNDARY U1047 ON BE TO DERRYHUBBERT RD C161 | C       | single          | Lough Neagh South West |         2   |         5.5 | resurfacing_40mm         |                 1033.7 |
| S34         | 7060C0165_01 TARTARAGHAN RD1: C0164 03 CLANTILEW RD TO A0004 03 DUNGANNON RD    | C       | single          | Lough Neagh South West |         1.9 |         5.5 | resurfacing_40mm         |                 1005.3 |
| S35         | 7060C0161_08 BIRCHES RD1: B0196 03 CLONMAKATE RD TO DIVISIONAL BOUNDARY         | C       | single          | Lough Neagh South West |         1.9 |         5.5 | resurfacing_40mm         |                  970.9 |
| S36         | 7125C0640_07 WASHING BAY RD1: WASHING BAY RD U1017 TO WASHING BAY RD C642       | C       | single          | Lough Neagh South West |         0.5 |         5.5 | resurfacing_40mm         |                  251.6 |