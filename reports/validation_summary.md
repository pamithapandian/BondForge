# BondForge Phase 6 Validation Summary

Validation date: 2026-12-04
Python: 3.13.12
BondForge requirements: requirements-validation.txt (optional reference dependency)
QuantLib: 1.44

## Pytest suite results (separate from reference comparisons)

Test cases: 212 | Passed: 212 | Failed: 0 | Skipped: 0

## Reference comparison results

Cases: 106 | Passed: 100 | Failed: 0 | Skipped: 6

Reference comparisons are separate from Pytest unit and invariant results. A skipped case is not a pass.

## Comparisons

| Case | Convention | BondForge | Reference | Absolute difference | Tolerance | Status |
|---|---|---:|---:|---:|---:|---|
| day-count-act_act_isda | ACT/ACT ISDA | 0.4972677595628415300546448087431694 | 0.4972677595628415 | 3.00546448087431694E-17 | 1E-12 | pass |
| day-count-act_act_icma | ACT/ACT ICMA | 0.5 | 0.5 | 0.0 | 1E-12 | pass |
| day-count-act_365_fixed | ACT/365 Fixed | 0.4986301369863013698630136986301370 | 0.4986301369863014 | 3.01369863013698630E-17 | 1E-12 | pass |
| day-count-act_360 | ACT/360 | 0.5055555555555555555555555555555556 | 0.5055555555555555 | 5.55555555555555556E-17 | 1E-12 | pass |
| day-count-thirty_360_us | 30/360 US | 0.5 | 0.5 | 0.0 | 1E-12 | pass |
| day-count-thirty_e_360 | 30E/360 | 0.5 | 0.5 | 0.0 | 1E-12 | pass |
| day-count-thirty_e_360_isda | 30E/360 ISDA | 0.5 | 0.5 | 0.0 | 1E-12 | pass |
| day-count-isda-leap-boundary | ACT/ACT ISDA | 0.005471966464555730219327793996556628 | 0.005471966464555731 | 7.80672206003443372E-19 | 1E-12 | pass |
| day-count-30e-isda-maturity-exception | 30E/360 ISDA |  |  |  |  | skipped |
| schedule-regular-1 | unadjusted EOM schedule | [datetime.date(2024, 1, 31), datetime.date(2025, 1, 31), datetime.date(2026, 1, 31)] | [datetime.date(2024, 1, 31), datetime.date(2025, 1, 31), datetime.date(2026, 1, 31)] | 0 | exact dates | pass |
| schedule-regular-2 | unadjusted EOM schedule | [datetime.date(2024, 1, 31), datetime.date(2024, 7, 31), datetime.date(2025, 1, 31), datetime.date(2025, 7, 31), datetime.date(2026, 1, 31)] | [datetime.date(2024, 1, 31), datetime.date(2024, 7, 31), datetime.date(2025, 1, 31), datetime.date(2025, 7, 31), datetime.date(2026, 1, 31)] | 0 | exact dates | pass |
| schedule-regular-4 | unadjusted EOM schedule | [datetime.date(2024, 1, 31), datetime.date(2024, 4, 30), datetime.date(2024, 7, 31), datetime.date(2024, 10, 31), datetime.date(2025, 1, 31), datetime.date(2025, 4, 30), datetime.date(2025, 7, 31), datetime.date(2025, 10, 31), datetime.date(2026, 1, 31)] | [datetime.date(2024, 1, 31), datetime.date(2024, 4, 30), datetime.date(2024, 7, 31), datetime.date(2024, 10, 31), datetime.date(2025, 1, 31), datetime.date(2025, 4, 30), datetime.date(2025, 7, 31), datetime.date(2025, 10, 31), datetime.date(2026, 1, 31)] | 0 | exact dates | pass |
| schedule-regular-12 | unadjusted EOM schedule | [datetime.date(2024, 1, 31), datetime.date(2024, 2, 29), datetime.date(2024, 3, 31), datetime.date(2024, 4, 30), datetime.date(2024, 5, 31), datetime.date(2024, 6, 30), datetime.date(2024, 7, 31), datetime.date(2024, 8, 31), datetime.date(2024, 9, 30), datetime.date(2024, 10, 31), datetime.date(2024, 11, 30), datetime.date(2024, 12, 31), datetime.date(2025, 1, 31), datetime.date(2025, 2, 28), datetime.date(2025, 3, 31), datetime.date(2025, 4, 30), datetime.date(2025, 5, 31), datetime.date(2025, 6, 30), datetime.date(2025, 7, 31), datetime.date(2025, 8, 31), datetime.date(2025, 9, 30), datetime.date(2025, 10, 31), datetime.date(2025, 11, 30), datetime.date(2025, 12, 31), datetime.date(2026, 1, 31)] | [datetime.date(2024, 1, 31), datetime.date(2024, 2, 29), datetime.date(2024, 3, 31), datetime.date(2024, 4, 30), datetime.date(2024, 5, 31), datetime.date(2024, 6, 30), datetime.date(2024, 7, 31), datetime.date(2024, 8, 31), datetime.date(2024, 9, 30), datetime.date(2024, 10, 31), datetime.date(2024, 11, 30), datetime.date(2024, 12, 31), datetime.date(2025, 1, 31), datetime.date(2025, 2, 28), datetime.date(2025, 3, 31), datetime.date(2025, 4, 30), datetime.date(2025, 5, 31), datetime.date(2025, 6, 30), datetime.date(2025, 7, 31), datetime.date(2025, 8, 31), datetime.date(2025, 9, 30), datetime.date(2025, 10, 31), datetime.date(2025, 11, 30), datetime.date(2025, 12, 31), datetime.date(2026, 1, 31)] | 0 | exact dates | pass |
| schedule-short-first | short-first | [datetime.date(2024, 1, 15), datetime.date(2024, 1, 31), datetime.date(2024, 7, 31), datetime.date(2025, 1, 31), datetime.date(2025, 7, 31), datetime.date(2026, 1, 31)] | [datetime.date(2024, 1, 15), datetime.date(2024, 1, 31), datetime.date(2024, 7, 31), datetime.date(2025, 1, 31), datetime.date(2025, 7, 31), datetime.date(2026, 1, 31)] | 0 | exact dates | pass |
| schedule-long-first | long-first | [datetime.date(2024, 1, 15), datetime.date(2024, 7, 31), datetime.date(2025, 1, 31), datetime.date(2025, 7, 31), datetime.date(2026, 1, 31)] | [datetime.date(2024, 1, 15), datetime.date(2024, 7, 31), datetime.date(2025, 1, 31), datetime.date(2025, 7, 31), datetime.date(2026, 1, 31)] | 0 | exact dates | pass |
| schedule-short-last | short-last | [datetime.date(2024, 1, 31), datetime.date(2024, 7, 31), datetime.date(2025, 1, 31), datetime.date(2025, 7, 31), datetime.date(2026, 1, 31), datetime.date(2026, 4, 15)] | [datetime.date(2024, 1, 31), datetime.date(2024, 7, 31), datetime.date(2025, 1, 31), datetime.date(2025, 7, 31), datetime.date(2026, 1, 31), datetime.date(2026, 4, 15)] | 0 | exact dates | pass |
| schedule-long-last | long-last | [datetime.date(2024, 1, 31), datetime.date(2024, 7, 31), datetime.date(2025, 1, 31), datetime.date(2025, 7, 31), datetime.date(2026, 4, 15)] | [datetime.date(2024, 1, 31), datetime.date(2024, 7, 31), datetime.date(2025, 1, 31), datetime.date(2025, 7, 31), datetime.date(2026, 4, 15)] | 0 | exact dates | pass |
| schedule-custom-first-last | custom coupon dates | [datetime.date(2024, 1, 15), datetime.date(2024, 4, 30), datetime.date(2024, 7, 31), datetime.date(2024, 10, 31), datetime.date(2025, 1, 31), datetime.date(2025, 4, 30), datetime.date(2025, 7, 31), datetime.date(2025, 10, 31), datetime.date(2026, 1, 31)] | [datetime.date(2024, 1, 15), datetime.date(2024, 4, 30), datetime.date(2024, 7, 31), datetime.date(2024, 10, 31), datetime.date(2025, 1, 31), datetime.date(2025, 4, 30), datetime.date(2025, 7, 31), datetime.date(2025, 10, 31), datetime.date(2026, 1, 31)] | 0 | exact dates | pass |
| schedule-following-weekend-holiday | Following | [datetime.date(2024, 4, 8), datetime.date(2024, 7, 9), datetime.date(2024, 10, 7), datetime.date(2025, 1, 6)] | [datetime.date(2024, 4, 8), datetime.date(2024, 7, 9), datetime.date(2024, 10, 7), datetime.date(2025, 1, 6), datetime.date(2025, 1, 6)] | 0 | exact dates | pass |
| regular-semiannual-dirty-price | ACT/ACT ICMA | 1000.000000000000000000000000000000 | 1000.0 | 0E-30 | 0.02500001 | pass |
| regular-semiannual-clean-price | ACT/ACT ICMA | 1000.000000000000000000000000000000 | 1000.0 | 0E-30 | 0.02500001 | pass |
| regular-semiannual-accrued-interest | ACT/ACT ICMA | 0.00 | 0.0 | 0.00 | 0.02500001 | pass |
| regular-semiannual-macaulay-duration | ACT/ACT ICMA | 1.928011781605026044311603139826758 | 1.928011781605026 | 4.4311603139826758E-17 | 0.00010000004 | pass |
| regular-semiannual-modified-duration | ACT/ACT ICMA | 1.880987104004903457864978673001715 | 1.8809871040049035 | 4.2135021326998285E-17 | 0.00010000004 | pass |
| regular-semiannual-convexity | ACT/ACT ICMA | 4.53114115143478595504784418056311 | 4.531141151434787 | 1.04495215581943689E-15 | 0.00030000012 | pass |
| regular-semiannual-dv01 | central 1 bp finite difference | 0.1880987125970585766530323639845 | 0.18809871259705 | 8.5766530323639845E-15 | 0.02500001 | pass |
| regular-semiannual-yield-round-trip | ACT/ACT ICMA | 0.05 | 0.05 | 0.00 | 0.00002658179840443481172933575656 | pass |
| regular-semiannual-yield-from-reference-price | ACT/ACT ICMA | 0.05000000000000001780598872117709058 | 0.05 | 1.780598872117709058E-17 | 0.00002658179840443481172933575656 | pass |
| zero-coupon-dirty-price | ACT/365 Fixed | 924.4568710838906075956798162673264 | 924.4568710838907 | 9.24043201837326736E-14 | 0.02500001 | pass |
| zero-coupon-clean-price | ACT/365 Fixed | 924.4568710838906075956798162673264 | 924.4568710838907 | 9.24043201837326736E-14 | 0.02500001 | pass |
| zero-coupon-accrued-interest | ACT/365 Fixed | 0.00 | 0.0 | 0.00 | 0.02500001 | pass |
| zero-coupon-yield-round-trip | ACT/365 Fixed | 0.04 | 0.039999999999999925 | 7.5E-17 | 1E-8 | pass |
| zero-coupon-yield-from-reference-price | ACT/365 Fixed | 0.04000000000000072956503019872473760 | 0.04 | 7.2956503019872473760E-16 | 1E-8 | pass |
| annual-compounding-dirty-price | ACT/365 Fixed | 1018.886072854877264042905088507842 | 1018.8831753790948 | 0.002897475782464042905088507842 | 0.01500001 | pass |
| annual-compounding-clean-price | ACT/365 Fixed | 1018.886072854877264042905088507842 | 1018.8831753790948 | 0.002897475782464042905088507842 | 0.01500001 | pass |
| annual-compounding-accrued-interest | ACT/365 Fixed | 0.00 | 0.0 | 0.00 | 0.01500001 | pass |
| annual-compounding-macaulay-duration | ACT/365 Fixed | 1.955426920895298561154727377789411 | 1.955429630124523 | 0.000002709229224438845272622210589 | 0.00005896854755043267267438566731 | pass |
| annual-compounding-modified-duration | ACT/365 Fixed | 1.880218193168556308802622478643664 | 1.8802207981966568 | 0.000002605028100491197377521356336 | 0.00005896854755043267267438566731 | pass |
| annual-compounding-convexity | ACT/365 Fixed | 5.384796290181210735865530147436014 | 5.384806323245181 | 0.000010033063970264134469852563986 | 0.0001770672003158197513729498394 | pass |
| annual-compounding-dv01 | central 1 bp finite difference | 0.1915728165998287231894888756305 | 0.19157253723295 | 2.793668787231894888756305E-7 | 0.01500001 | pass |
| annual-compounding-yield-round-trip | ACT/365 Fixed | 0.04 | 0.03999848753396403 | 0.00000151246603597 | 0.00001565985252049179818850796610 | pass |
| annual-compounding-yield-from-reference-price | ACT/365 Fixed | 0.04000151247038240477350599041275430 | 0.04 | 0.00000151247038240477350599041275430 | 0.00001565985252049179818850796610 | pass |
| quarterly-compounding-dirty-price | ACT/365 Fixed | 1028.873718848727691800508356244976 | 1028.8899417345922 | 0.016222885864508199491643755024 | 0.04500001 | pass |
| quarterly-compounding-clean-price | ACT/365 Fixed | 1028.873718848727691800508356244976 | 1028.8899417345922 | 0.016222885864508199491643755024 | 0.04500001 | pass |
| quarterly-compounding-accrued-interest | ACT/365 Fixed | 0.00 | 0.0 | 0.00 | 0.04500001 | pass |
| quarterly-compounding-macaulay-duration | ACT/365 Fixed | 1.919666620149140123407511240671768 | 1.9196571023056135 | 0.000009517843526623407511240671768 | 0.0001751882783039202201656505471 | pass |
| quarterly-compounding-modified-duration | ACT/365 Fixed | 1.903015236826904707219341998187626 | 1.9030058015421198 | 0.000009435284784907219341998187626 | 0.0001751882783039202201656505471 | pass |
| quarterly-compounding-convexity | ACT/365 Fixed | 4.189078264416508587210072987412835 | 4.189047300177252 | 0.000030964239256587210072987412835 | 0.0005260448027975248254837068484 | pass |
| quarterly-compounding-dv01 | central 1 bp finite difference | 0.1957962381433598605309466368075 | 0.19579835459575 | 0.0000021164523901394690533631925 | 0.04500001 | pass |
| quarterly-compounding-yield-round-trip | ACT/365 Fixed | 0.035 | 0.03500828558237367 | 0.00000828558237367 | 0.00004596616445072601656954915923 | pass |
| quarterly-compounding-yield-from-reference-price | ACT/365 Fixed | 0.03499171447941284469987954047574687 | 0.035 | 0.00000828552058715530012045952425313 | 0.00004596616445072601656954915923 | pass |
| monthly-compounding-dirty-price | ACT/360 | 1039.438577723053349286065676579972 | 1039.349270853545 | 0.089306869508349286065676579972 | 0.12500001 | pass |
| monthly-compounding-clean-price | ACT/360 | 1039.438577723053349286065676579972 | 1039.349270853545 | 0.089306869508349286065676579972 | 0.12500001 | pass |
| monthly-compounding-accrued-interest | ACT/360 | 0.00 | 0.0 | 0.00 | 0.12500001 | pass |
| monthly-compounding-macaulay-duration | ACT/360 | 1.937416380697674013404804756333245 | 1.9374911763579954 | 0.000074795660321386595195243666755 | 0.0004883779959485539224043841437 | pass |
| monthly-compounding-modified-duration | ACT/360 | 1.932584918401669838807785293100494 | 1.9326595275391476 | 0.000074609137477761192214706899506 | 0.0004883779959485539224043841437 | pass |
| monthly-compounding-convexity | ACT/360 | 4.010363035193094408624318528033464 | 4.010573326430529 | 0.000210291237434591375681471966536 | 0.001480056648832978692619953058 | pass |
| monthly-compounding-dv01 | central 1 bp finite difference | 0.200880333401750482065375976435 | 0.2008708285872 | 0.000009504814550482065375976435 | 0.12500001 | pass |
| monthly-compounding-yield-round-trip | ACT/360 | 0.03 | 0.02995554220029204 | 0.00004445779970796 | 0.0001244522137365580451504094941 | pass |
| monthly-compounding-yield-from-reference-price | ACT/360 | 0.03004445979775247329505040325374596 | 0.03 | 0.00004445979775247329505040325374596 | 0.0001244522137365580451504094941 | pass |
| thirty-360-us-dirty-price | 30/360 US | 1009.461850527570221841121466852804 | 1009.46185052757 | 2.21841121466852804E-13 | 0.02500001 | pass |
| thirty-360-us-clean-price | 30/360 US | 1009.461850527570221841121466852804 | 1009.46185052757 | 2.21841121466852804E-13 | 0.02500001 | pass |
| thirty-360-us-accrued-interest | 30/360 US | 0.00 | 0.0 | 0.00 | 0.02500001 | pass |
| thirty-360-us-macaulay-duration | 30/360 US | 1.928397968704378868459857714683607 | 1.9283979687043793 | 4.31540142285316393E-16 | 0.00009906272331910062483525895177 | pass |
| thirty-360-us-modified-duration | 30/360 US | 1.885963783573964663530423192844603 | 1.885963783573965 | 3.36469576807155397E-16 | 0.00009906272331910062483525895177 | pass |
| thirty-360-us-convexity | 30/360 US | 4.554508208785801204170143691749147 | 4.554508208785802 | 7.95829856308250853E-16 | 0.0002971881699573018745057768553 | pass |
| thirty-360-us-dv01 | central 1 bp finite difference | 0.190380851333751783130349005882 | 0.1903808513335 | 2.51783130349005882E-13 | 0.02500001 | pass |
| thirty-360-us-yield-round-trip | 30/360 US | 0.045 | 0.044999999999999735 | 2.65E-16 | 0.00002626315631877443573256422341 | pass |
| thirty-360-us-yield-from-reference-price | 30/360 US | 0.04500000000000018220498562638224260 | 0.045 | 1.8220498562638224260E-16 | 0.00002626315631877443573256422341 | pass |
| thirty-e-360-dirty-price | 30E/360 | 1009.461850527570221841121466852804 | 1009.46185052757 | 2.21841121466852804E-13 | 0.02500001 | pass |
| thirty-e-360-clean-price | 30E/360 | 1009.461850527570221841121466852804 | 1009.46185052757 | 2.21841121466852804E-13 | 0.02500001 | pass |
| thirty-e-360-accrued-interest | 30E/360 | 0.00 | 0.0 | 0.00 | 0.02500001 | pass |
| thirty-e-360-macaulay-duration | 30E/360 | 1.928397968704378868459857714683607 | 1.9283979687043793 | 4.31540142285316393E-16 | 0.00009906272331910062483525895177 | pass |
| thirty-e-360-modified-duration | 30E/360 | 1.885963783573964663530423192844603 | 1.885963783573965 | 3.36469576807155397E-16 | 0.00009906272331910062483525895177 | pass |
| thirty-e-360-convexity | 30E/360 | 4.554508208785801204170143691749147 | 4.554508208785802 | 7.95829856308250853E-16 | 0.0002971881699573018745057768553 | pass |
| thirty-e-360-dv01 | central 1 bp finite difference | 0.190380851333751783130349005882 | 0.1903808513335 | 2.51783130349005882E-13 | 0.02500001 | pass |
| thirty-e-360-yield-round-trip | 30E/360 | 0.045 | 0.044999999999999735 | 2.65E-16 | 0.00002626315631877443573256422341 | pass |
| thirty-e-360-yield-from-reference-price | 30E/360 | 0.04500000000000018220498562638224260 | 0.045 | 1.8220498562638224260E-16 | 0.00002626315631877443573256422341 | pass |
| quarterly-coupon-continuous-yield-dirty-price | ACT/365 Fixed | 1028.573080309675497996836696522006 | 1028.5892999456744 | 0.016219635998902003163303477994 | 0.04500001 | pass |
| quarterly-coupon-continuous-yield-clean-price | ACT/365 Fixed | 1028.573080309675497996836696522006 | 1028.5892999456744 | 0.016219635998902003163303477994 | 0.04500001 | pass |
| quarterly-coupon-continuous-yield-accrued-interest | ACT/365 Fixed | 0.00 | 0.0 | 0.00 | 0.04500001 | pass |
| quarterly-coupon-continuous-yield-macaulay-duration | continuous yield |  |  |  |  | skipped |
| quarterly-coupon-continuous-yield-modified-duration | continuous yield |  |  |  |  | skipped |
| quarterly-coupon-continuous-yield-convexity | continuous yield |  |  |  |  | skipped |
| quarterly-coupon-continuous-yield-dv01 | continuous yield |  |  |  |  | skipped |
| quarterly-coupon-continuous-yield-yield-round-trip | continuous yield |  |  |  |  | skipped |
| yield-scenario-0 | semiannual | 1100.14 | 1100.13698630137 | 0.00301369863 | 0.03 | pass |
| yield-scenario--0.02 | semiannual | 1143.775783743235812699661978330555 | 1143.7726457366782 | 0.003138006557612699661978330555 | 0.03 | pass |
| yield-scenario-0.04 | semiannual | 1019.065179917097737944209536701437 | 1019.0623969723831 | 0.002782944714637944209536701437 | 0.03 | pass |
| yield-scenario-0.06 | semiannual | 981.3913228792818897901801322022911 | 981.3886470773109 | 0.0026758019709897901801322022911 | 0.03 | pass |
| settlement-before-coupon-dirty | ACT/ACT ICMA | 1024.860943895400825475962175765113 | 1024.8609438954009 | 7.4524037824234887E-14 | 0.03 | pass |
| settlement-before-coupon-clean | ACT/ACT ICMA | 1000.000943895400825475962175765113 | 999.9983065327636 | 0.002637362637225475962175765113 | 0.03 | pass |
| settlement-before-coupon-accrued | ACT/ACT ICMA | 24.86 | 24.862637362637273 | 0.002637362637273 | 0.03 | pass |
| settlement-after-coupon-dirty | ACT/ACT ICMA | 1000.134207986555544002636251083111 | 1000.1342079865556 | 5.5997363748916889E-14 | 0.03 | pass |
| settlement-after-coupon-clean | ACT/ACT ICMA | 999.994207986555544002636251083111 | 999.9983384213383 | 0.004130434782755997363748916889 | 0.03 | pass |
| settlement-after-coupon-accrued | ACT/ACT ICMA | 0.14 | 0.13586956521738358 | 0.00413043478261642 | 0.03 | pass |
| curve-discount-linear_zero | linear_zero | 0.9489192954968229986890382921716903 | 0.948919295496823 | 1.3109617078283097E-18 | 1E-12 | pass |
| curve-zero-rate-linear_zero | linear_zero | 0.03498630136986301369863013698630137 | 0.03498630136986304 | 2.630136986301369863E-17 | 1E-12 | pass |
| curve-forward-linear_zero | continuous | 0.04999999999999999999999999999999979 | 0.05000000000000007 | 7.000000000000000021E-17 | 1E-12 | pass |
| curve-forward-simple-linear_zero | simple | 0.051271096376024039697517636335645 | 0.05127109637602412 | 8.0302482363664355E-17 | 1E-12 | pass |
| curve-discount-linear_log_discount_factor | linear_log_discount_factor | 0.9465499779235228057487414902920947 | 0.9465499779235228 | 5.7487414902920947E-18 | 1E-12 | pass |
| curve-zero-rate-linear_log_discount_factor | linear_log_discount_factor | 0.03665447897623400365630712979890312 | 0.036654478976234015 | 1.134369287020109688E-17 | 1E-12 | pass |
| curve-forward-linear_log_discount_factor | continuous | 0.04999999999999999999999999999999979 | 0.05000000000000007 | 7.000000000000000021E-17 | 1E-12 | pass |
| curve-forward-simple-linear_log_discount_factor | simple | 0.051271096376024039697517636335645 | 0.05127109637602412 | 8.0302482363664355E-17 | 1E-12 | pass |
| curve-bond-dirty-price | continuous zero curve / linear zero | 1026.390266651697011767691531684118 | 1026.3904321371128 | 0.000165485415788232308468315882 | 0.03 | pass |
| curve-bond-settlement-relative-price | continuous zero curve / linear zero | 1033.755963568877579005801684139479 | 1033.7561302418683 | 0.000166672990720994198315860521 | 0.03 | pass |

## Corrections and discrepancy review

A calendar with all seven weekdays marked as weekends is rejected because no following or preceding business day can be found.

No failed reference comparisons were observed.

## Test commands

- Unit: `$env:PYTHONPATH='src'; python -m pytest -m unit`
- Property: `$env:PYTHONPATH='src'; python -m pytest -m property`
- QuantLib reference: `$env:PYTHONPATH='src'; python -m pytest -m reference`
- Edge: `$env:PYTHONPATH='src'; python -m pytest -m edge`
- API integration: `$env:PYTHONPATH='src'; python -m pytest -m integration`

Numerical comparisons use Decimal for BondForge results and convert QuantLib binary-float outputs through their decimal string representation. See JSON for inputs, relative differences, and explanations.
