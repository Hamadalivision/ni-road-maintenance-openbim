# Data profile (Step 01)

```
## 1. DfI Highway Network register
Sections: 72,843   Total km: 27,810.5
Adoption status: {'Adopted': 71821, 'Pending': 629, 'Owned and Maintained': 229, 'Unadopted': 162, 'Closed': 2}
km by CLASS:
       count      sum
CLASS                
A       2188   2560.3
B       1892   2930.4
C       2550   4714.5
F      22455   1174.6
L        230     54.3
M        198    277.5
P         95     13.0
U      43204  16086.0
Register vs official 2024/25:
       register_km  official_km_2024_25  ratio
CLASS                                         
A           2560.3              2299.10  1.114
B           2930.4              2942.00  0.996
C           4714.5              4729.00  0.997
F           1174.6                  NaN    NaN
L             54.3                  NaN    NaN
M            277.5               114.68  2.420
P             13.0                  NaN    NaN
U          16086.0             15886.00  1.013
Note: register measures each carriageway of dual roads separately, so M and dual A can exceed route km.
Section types (all classes): ?, Car Park, DUAL 1-LANE, DUAL 2-LANE, Footway, MAINTAINED LANEWAY - BUILDINGS, MAINTAINED LANEWAY - LAND ONLY, MOTORWAY SECTION, ONEWAY 1-LANE CARRIAGEWAY, ONEWAY 2-LANE CARRIAGEWAY, ROUNDABOUT (1-LANE), ROUNDABOUT (2-LANE), ROUNDABOUT (3-LANE), SINGLE 1-LANE CARRIAGEWAY, SINGLE 2-LANE CARRIAGEWAY, SLIP 1-LANE CARRIAGEWAY, SLIP 1-LANE CARRIAGEWAY WITH HARD SHOULDER, SLIP 2-LANE CARRIAGEWAY, SLIP 2-LANE CARRIAGEWAY WITH HARD SHOULDER, Single Carriageway, WIDE SINGLE 2-LANE CARRIAGEWAY, WIDE SINGLE 3-LANE CARRIAGEWAY

## 2. DfI surface defects
file_year  defects  matched_to_section_pct  has_coords_pct
     2019   123074                    99.7           100.0
     2020   108840                    99.6           100.0
     2021   135850                    99.8           100.0
     2022   134171                    99.9           100.0
     2023   134099                    99.9           100.0
     2024   122481                    99.9           100.0
     2025   137376                   100.0           100.0
Most common defect types (2024/25):
DEFECT_DETAIL
BITMAC POTHOLE (CBPH)               64300
ASPHALT POTHOLE (CAPH)              23486
BITMAC EDGE DETERIORATION (CBED)     6498
CONCRETE POTHOLE (CCPH)              2713
ASPHALT POTHOLE (FAPH)               2647
ASPHALT CRACKED (CACR)               2625
BITMAC POTHOLE (FBPH)                2567
BITMAC RUTTED (CBRT)                 2375
Mean defects per km per year by class:
CLASS
A    6.1
B    5.7
C    4.4
F    1.2
L    0.1
M    0.1
P    2.5
U    4.6
Share of sections with zero defects in all years (%):
CLASS
A    13.3
B     3.9
C     3.2
F    79.9
L    94.4
M    82.3
P    53.7
U    33.7

## 3. Traffic counters (2023 summary)
Counter sites: 238   with valid 2023 AADT: 67
Sites with AADT by class:
            count   median     mean
road_class                         
A              46  13008.0  16074.0
B               6   2419.0   3309.0
C               1   3577.0   3577.0
M              14  45203.0  44697.0
Share of class km on a road number that has a 2023 counter (%):
CLASS
A    55.1
B     5.6
C     0.3
M    94.4

## 4. OSNI 50k transport lines
km by TEMA:
            count     sum
TEMA                     
<4M_TARRED   7471  7447.9
<4M_T_OVER     10     1.8
A_CLASS      3908  2088.2
B_CLASS      4074  2846.5
CL_MINOR     9594  8022.7
CL_M_OVER      45     6.0
CL_RAIL       155   303.3
DUAL_CARR     286   148.3
MOTORWAY      189   152.8
RL_TUNNEL       5     1.2
UNSHOWN_RL    123    25.7

## 5. Open LiDAR coverage of classified roads
LiDAR extent area: 2,319 km2 (NI land area ~13,843 km2)
Road km inside open LiDAR extents:
                km  km_in_lidar   pct
TEMA                                 
<4M_TARRED  7447.9        804.9  10.8
<4M_T_OVER     1.8          1.2  68.0
A_CLASS     2088.2        831.8  39.8
B_CLASS     2846.5        677.1  23.8
CL_MINOR    8022.7       1628.1  20.3
CL_M_OVER      6.0          4.7  78.4
CL_RAIL      303.3        203.1  66.9
DUAL_CARR    148.3         97.5  65.7
MOTORWAY     152.8        114.3  74.8
RL_TUNNEL      1.2          0.2  16.3
UNSHOWN_RL    25.7         17.2  66.7
```
