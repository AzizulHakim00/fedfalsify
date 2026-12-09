```
Drive already mounted at /content/drive; to attempt to forcibly remount, call drive.mount("/content/drive", force_remount=True).
========================================================================
FEDFALSIFY-IS | E07-D2 | EXPANDED MATCHED BENCHMARK
CPU | 18 development conditions | no confirmation seeds
========================================================================
[PASS] D1: 174 evidence files verified
[PASS] D1R: 345 evidence files verified
[PASS] D1R2: 226 evidence files verified
[RUN] Verify pinned revision
[DONE] Verify pinned revision | 0.5s
[RUN] Restore locked dependencies
[DONE] Restore locked dependencies | 0.6s
[RUN] Check dependencies
[DONE] Check dependencies | 0.1s
[PASS] Existing checkpoint receipts and binary hashes verified: 26
[PASS] Generation recovery adapter registered; original protocol unchanged
[EXPORT] FedFalsify_E07D2_Partial_Tables.zip | conditions 1/18 | primary 15/162
[RUN] GP_RECOVERY_TEST interrupt
      GP initializing | session 20s
      GP initializing | session 40s
      GP saved 0/2 | session 60s
      GP saved 0/2 | session 80s
[TEST STOP] GP_RECOVERY_TEST interrupt | expected exit 75
[RUN] GP_RECOVERY_TEST resume
      GP saved 1/2 | session 20s
[DONE] GP_RECOVERY_TEST resume | 35.5s
[PASS] Native GP recovery test: generation 1 restored, generation 2 completed
[EXPORT] FedFalsify_E07D2_Partial_Tables.zip | conditions 1/18 | primary 15/162
[REUSE] Complete condition D2_01_02

------------------------------------------------------------------------
CONDITION D2_01_01 | covariate_only | standard | noise 0.1
------------------------------------------------------------------------
[REUSE] D2_01_01 fixed adaptive_group PASS
[REUSE] D2_01_01 fixed adaptive_group_blind PASS
[REUSE] D2_01_01 fixed structured_group PASS
[REUSE] D2_01_01 fixed pooled_BIC PASS
[REUSE] D2_01_01 fixed dsl_sample PASS
[REUSE] D2_01_01 fixed dirty_sample PASS
[EXPORT] FedFalsify_E07D2_Partial_Tables.zip | conditions 1/18 | primary 15/162
[RUN] SEARCH D2_01_01 federated
      GP initializing | session 20s
      GP initializing | session 40s
      GP initializing | session 60s
      GP initializing | session 80s
      GP initializing | session 100s
      GP initializing | session 120s
      GP saved 0/50 | session 140s
      GP saved 0/50 | session 160s
      GP saved 0/50 | session 180s
      GP saved 0/50 | session 200s
      GP saved 0/50 | session 220s
      GP saved 0/50 | session 240s
      GP saved 0/50 | session 260s
      GP saved 0/50 | session 280s
      GP saved 0/50 | session 300s
      GP saved 0/50 | session 320s
      GP saved 0/50 | session 340s
      GP saved 1/50 | session 360s
      GP saved 1/50 | session 380s
      GP saved 1/50 | session 400s
      GP saved 1/50 | session 420s
      GP saved 1/50 | session 440s
      GP saved 2/50 | session 460s
      GP saved 2/50 | session 480s
      GP saved 2/50 | session 500s
      GP saved 2/50 | session 520s
      GP saved 2/50 | session 540s
      GP saved 2/50 | session 560s
      GP saved 3/50 | session 580s
      GP saved 3/50 | session 600s
      GP saved 3/50 | session 620s
      GP saved 3/50 | session 640s
      GP saved 4/50 | session 660s
      GP saved 4/50 | session 680s
      GP saved 4/50 | session 700s
      GP saved 4/50 | session 720s
      GP saved 4/50 | session 740s
      GP saved 5/50 | session 760s
      GP saved 5/50 | session 781s
      GP saved 5/50 | session 801s
      GP saved 5/50 | session 821s
      GP saved 5/50 | session 841s
      GP saved 6/50 | session 861s
      GP saved 6/50 | session 881s
      GP saved 6/50 | session 901s
      GP saved 6/50 | session 921s
      GP saved 6/50 | session 941s
      GP saved 6/50 | session 961s
      GP saved 6/50 | session 981s
      GP saved 7/50 | session 1001s
      GP saved 7/50 | session 1021s
      GP saved 7/50 | session 1041s
      GP saved 7/50 | session 1061s
      GP saved 7/50 | session 1081s
      GP saved 8/50 | session 1101s
      GP saved 8/50 | session 1121s
      GP saved 8/50 | session 1141s
      GP saved 8/50 | session 1161s
      GP saved 9/50 | session 1181s
      GP saved 9/50 | session 1201s
      GP saved 9/50 | session 1221s
      GP saved 9/50 | session 1241s
      GP saved 9/50 | session 1261s
      GP saved 10/50 | session 1281s
      GP saved 10/50 | session 1301s
      GP saved 10/50 | session 1321s
      GP saved 10/50 | session 1341s
      GP saved 11/50 | session 1361s
      GP saved 11/50 | session 1381s
      GP saved 11/50 | session 1401s
      GP saved 11/50 | session 1421s
      GP saved 11/50 | session 1441s
      GP saved 11/50 | session 1461s
      GP saved 12/50 | session 1481s
      GP saved 12/50 | session 1501s
      GP saved 12/50 | session 1521s
      GP saved 12/50 | session 1541s
      GP saved 13/50 | session 1561s
      GP saved 13/50 | session 1581s
      GP saved 13/50 | session 1601s
      GP saved 13/50 | session 1621s
      GP saved 13/50 | session 1641s
      GP saved 13/50 | session 1661s
      GP saved 14/50 | session 1681s
      GP saved 14/50 | session 1701s
      GP saved 14/50 | session 1721s
      GP saved 14/50 | session 1741s
      GP saved 14/50 | session 1761s
      GP saved 15/50 | session 1781s
      GP saved 15/50 | session 1801s
      GP saved 15/50 | session 1821s
      GP saved 15/50 | session 1841s
      GP saved 15/50 | session 1861s
      GP saved 15/50 | session 1881s
      GP saved 16/50 | session 1901s
      GP saved 16/50 | session 1921s
      GP saved 16/50 | session 1941s
      GP saved 16/50 | session 1961s
      GP saved 16/50 | session 1981s
      GP saved 16/50 | session 2001s
      GP saved 16/50 | session 2021s
      GP saved 17/50 | session 2041s
      GP saved 17/50 | session 2061s
      GP saved 17/50 | session 2081s
      GP saved 17/50 | session 2101s
      GP saved 17/50 | session 2121s
      GP saved 18/50 | session 2141s
      GP saved 18/50 | session 2161s
      GP saved 18/50 | session 2181s
      GP saved 18/50 | session 2202s
      GP saved 18/50 | session 2222s
      GP saved 19/50 | session 2242s
      GP saved 19/50 | session 2262s
      GP saved 19/50 | session 2282s
      GP saved 19/50 | session 2302s
      GP saved 19/50 | session 2322s
      GP saved 19/50 | session 2342s
      GP saved 19/50 | session 2362s
      GP saved 19/50 | session 2382s
      GP saved 20/50 | session 2402s
      GP saved 20/50 | session 2422s
      GP saved 20/50 | session 2442s
      GP saved 20/50 | session 2462s
      GP saved 20/50 | session 2482s
      GP saved 20/50 | session 2502s
      GP saved 21/50 | session 2522s
      GP saved 21/50 | session 2542s
      GP saved 21/50 | session 2562s
      GP saved 21/50 | session 2582s
      GP saved 21/50 | session 2602s
      GP saved 21/50 | session 2622s
      GP saved 22/50 | session 2642s
      GP saved 22/50 | session 2662s
      GP saved 22/50 | session 2682s
      GP saved 22/50 | session 2702s
      GP saved 22/50 | session 2722s
      GP saved 22/50 | session 2742s
      GP saved 23/50 | session 2762s
      GP saved 23/50 | session 2782s
      GP saved 23/50 | session 2802s
      GP saved 23/50 | session 2822s
      GP saved 23/50 | session 2842s
      GP saved 23/50 | session 2862s
      GP saved 24/50 | session 2882s
      GP saved 24/50 | session 2902s
      GP saved 24/50 | session 2922s
      GP saved 24/50 | session 2942s
      GP saved 24/50 | session 2962s
      GP saved 24/50 | session 2982s
      GP saved 25/50 | session 3002s
      GP saved 25/50 | session 3022s
      GP saved 25/50 | session 3042s
      GP saved 25/50 | session 3062s
      GP saved 25/50 | session 3082s
      GP saved 25/50 | session 3102s
      GP saved 26/50 | session 3122s
      GP saved 26/50 | session 3142s
      GP saved 26/50 | session 3162s
      GP saved 26/50 | session 3182s
      GP saved 26/50 | session 3202s
      GP saved 26/50 | session 3222s
      GP saved 27/50 | session 3242s
      GP saved 27/50 | session 3262s
      GP saved 27/50 | session 3282s
      GP saved 27/50 | session 3302s
      GP saved 27/50 | session 3322s
      GP saved 28/50 | session 3342s
      GP saved 28/50 | session 3362s
      GP saved 28/50 | session 3382s
      GP saved 28/50 | session 3402s
      GP saved 28/50 | session 3422s
      GP saved 28/50 | session 3442s
      GP saved 28/50 | session 3462s
      GP saved 29/50 | session 3482s
      GP saved 29/50 | session 3503s
      GP saved 29/50 | session 3523s
      GP saved 29/50 | session 3543s
      GP saved 29/50 | session 3563s
      GP saved 29/50 | session 3583s
      GP saved 30/50 | session 3603s
      GP saved 30/50 | session 3623s
      GP saved 30/50 | session 3643s
      GP saved 30/50 | session 3663s
      GP saved 30/50 | session 3683s
      GP saved 30/50 | session 3703s
      GP saved 31/50 | session 3723s
      GP saved 31/50 | session 3743s
      GP saved 31/50 | session 3763s
      GP saved 31/50 | session 3783s
      GP saved 31/50 | session 3803s
      GP saved 31/50 | session 3823s
      GP saved 31/50 | session 3843s
      GP saved 32/50 | session 3863s
      GP saved 32/50 | session 3883s
      GP saved 32/50 | session 3903s
      GP saved 32/50 | session 3923s
      GP saved 32/50 | session 3943s
      GP saved 32/50 | session 3963s
      GP saved 32/50 | session 3983s
      GP saved 33/50 | session 4003s
      GP saved 33/50 | session 4023s
      GP saved 33/50 | session 4043s
      GP saved 33/50 | session 4063s
      GP saved 33/50 | session 4083s
      GP saved 33/50 | session 4103s
      GP saved 34/50 | session 4123s
      GP saved 34/50 | session 4143s
      GP saved 34/50 | session 4163s
      GP saved 34/50 | session 4183s
      GP saved 34/50 | session 4203s
      GP saved 34/50 | session 4223s
      GP saved 34/50 | session 4243s
      GP saved 35/50 | session 4263s
      GP saved 35/50 | session 4283s
      GP saved 35/50 | session 4303s
      GP saved 35/50 | session 4323s
      GP saved 35/50 | session 4343s
      GP saved 35/50 | session 4363s
      GP saved 35/50 | session 4383s
      GP saved 35/50 | session 4403s
      GP saved 36/50 | session 4423s
      GP saved 36/50 | session 4443s
      GP saved 36/50 | session 4463s
      GP saved 36/50 | session 4483s
      GP saved 36/50 | session 4503s
      GP saved 36/50 | session 4523s
      GP saved 36/50 | session 4543s
      GP saved 36/50 | session 4563s
      GP saved 36/50 | session 4583s
      GP saved 37/50 | session 4603s
      GP saved 37/50 | session 4623s
      GP saved 37/50 | session 4643s
      GP saved 37/50 | session 4663s
      GP saved 37/50 | session 4683s
      GP saved 37/50 | session 4703s
      GP saved 37/50 | session 4723s
      GP saved 38/50 | session 4743s
      GP saved 38/50 | session 4763s
      GP saved 38/50 | session 4783s
      GP saved 38/50 | session 4803s
      GP saved 38/50 | session 4823s
      GP saved 38/50 | session 4843s
      GP saved 38/50 | session 4863s
      GP saved 38/50 | session 4883s
      GP saved 39/50 | session 4903s
      GP saved 39/50 | session 4924s
      GP saved 39/50 | session 4944s
      GP saved 39/50 | session 4964s
      GP saved 39/50 | session 4984s
      GP saved 39/50 | session 5004s
      GP saved 39/50 | session 5024s
      GP saved 39/50 | session 5044s
      GP saved 40/50 | session 5064s
      GP saved 40/50 | session 5084s
      GP saved 40/50 | session 5104s
      GP saved 40/50 | session 5124s
      GP saved 40/50 | session 5144s
      GP saved 40/50 | session 5164s
      GP saved 40/50 | session 5184s
      GP saved 40/50 | session 5204s
      GP saved 41/50 | session 5224s
      GP saved 41/50 | session 5244s
      GP saved 41/50 | session 5264s
      GP saved 41/50 | session 5284s
      GP saved 41/50 | session 5304s
      GP saved 41/50 | session 5324s
      GP saved 41/50 | session 5344s
      GP saved 41/50 | session 5364s
      GP saved 41/50 | session 5384s
      GP saved 42/50 | session 5404s
      GP saved 42/50 | session 5424s
      GP saved 42/50 | session 5444s
      GP saved 42/50 | session 5464s
      GP saved 42/50 | session 5484s
      GP saved 42/50 | session 5504s
      GP saved 42/50 | session 5524s
      GP saved 42/50 | session 5544s
      GP saved 43/50 | session 5564s
      GP saved 43/50 | session 5584s
      GP saved 43/50 | session 5604s
      GP saved 43/50 | session 5624s
      GP saved 43/50 | session 5644s
      GP saved 43/50 | session 5664s
      GP saved 43/50 | session 5684s
      GP saved 44/50 | session 5704s
      GP saved 44/50 | session 5724s
      GP saved 44/50 | session 5744s
      GP saved 44/50 | session 5764s
      GP saved 44/50 | session 5784s
      GP saved 44/50 | session 5804s
      GP saved 44/50 | session 5824s
      GP saved 45/50 | session 5844s
      GP saved 45/50 | session 5864s
      GP saved 45/50 | session 5884s
      GP saved 45/50 | session 5904s
      GP saved 45/50 | session 5924s
      GP saved 45/50 | session 5944s
      GP saved 46/50 | session 5964s
      GP saved 46/50 | session 5984s
      GP saved 46/50 | session 6004s
      GP saved 46/50 | session 6024s
      GP saved 46/50 | session 6044s
      GP saved 46/50 | session 6064s
      GP saved 46/50 | session 6084s
      GP saved 47/50 | session 6104s
      GP saved 47/50 | session 6124s
      GP saved 47/50 | session 6144s
      GP saved 47/50 | session 6164s
      GP saved 47/50 | session 6184s
      GP saved 47/50 | session 6204s
      GP saved 47/50 | session 6224s
      GP saved 48/50 | session 6244s
      GP saved 48/50 | session 6264s
      GP saved 48/50 | session 6284s
      GP saved 48/50 | session 6305s
      GP saved 48/50 | session 6325s
      GP saved 49/50 | session 6345s
      GP saved 49/50 | session 6365s
      GP saved 49/50 | session 6385s
      GP saved 49/50 | session 6405s
      GP saved 49/50 | session 6425s
      GP saved 49/50 | session 6445s
      GP saved 49/50 | session 6465s
[DONE] SEARCH D2_01_01 federated | 6477.1s
[RESULT] D2_01_01 search federated PASS | fits 4 | primary 15/162
[RUN] SEARCH D2_01_01 centralized
      GP initializing | session 20s
      GP initializing | session 40s
      GP initializing | session 60s
      GP saved 0/50 | session 80s
      GP saved 0/50 | session 100s
      GP saved 0/50 | session 120s
      GP saved 0/50 | session 140s
      GP saved 1/50 | session 160s
      GP saved 1/50 | session 180s
      GP saved 1/50 | session 200s
      GP saved 2/50 | session 220s
      GP saved 2/50 | session 240s
      GP saved 3/50 | session 260s
      GP saved 3/50 | session 280s
      GP saved 4/50 | session 300s
      GP saved 5/50 | session 320s
      GP saved 5/50 | session 340s
      GP saved 6/50 | session 360s
      GP saved 6/50 | session 380s
      GP saved 7/50 | session 400s
      GP saved 7/50 | session 420s
      GP saved 8/50 | session 440s
      GP saved 9/50 | session 460s
      GP saved 9/50 | session 480s
      GP saved 9/50 | session 500s
      GP saved 10/50 | session 520s
      GP saved 11/50 | session 540s
      GP saved 11/50 | session 560s
      GP saved 12/50 | session 580s
      GP saved 12/50 | session 600s
      GP saved 13/50 | session 620s
      GP saved 14/50 | session 640s
      GP saved 14/50 | session 660s
      GP saved 15/50 | session 680s
      GP saved 16/50 | session 700s
      GP saved 16/50 | session 720s
      GP saved 17/50 | session 740s
      GP saved 17/50 | session 760s
      GP saved 18/50 | session 781s
      GP saved 19/50 | session 801s
      GP saved 19/50 | session 821s
      GP saved 20/50 | session 841s
      GP saved 20/50 | session 861s
      GP saved 21/50 | session 881s
      GP saved 22/50 | session 901s
      GP saved 22/50 | session 921s
      GP saved 23/50 | session 941s
      GP saved 23/50 | session 961s
      GP saved 24/50 | session 981s
      GP saved 25/50 | session 1001s
      GP saved 25/50 | session 1021s
      GP saved 26/50 | session 1041s
      GP saved 27/50 | session 1061s
      GP saved 27/50 | session 1081s
      GP saved 28/50 | session 1101s
      GP saved 28/50 | session 1121s
      GP saved 29/50 | session 1141s
      GP saved 29/50 | session 1161s
      GP saved 30/50 | session 1181s
      GP saved 30/50 | session 1201s
      GP saved 31/50 | session 1221s
      GP saved 31/50 | session 1241s
      GP saved 32/50 | session 1261s
      GP saved 32/50 | session 1281s
      GP saved 33/50 | session 1301s
      GP saved 33/50 | session 1321s
      GP saved 34/50 | session 1341s
      GP saved 34/50 | session 1361s
      GP saved 35/50 | session 1381s
      GP saved 35/50 | session 1401s
      GP saved 35/50 | session 1421s
      GP saved 36/50 | session 1441s
      GP saved 36/50 | session 1461s
      GP saved 36/50 | session 1481s
      GP saved 37/50 | session 1501s
      GP saved 37/50 | session 1521s
      GP saved 37/50 | session 1541s
      GP saved 38/50 | session 1561s
      GP saved 38/50 | session 1581s
      GP saved 38/50 | session 1601s
      GP saved 38/50 | session 1621s
      GP saved 39/50 | session 1641s
      GP saved 39/50 | session 1661s
      GP saved 39/50 | session 1681s
      GP saved 40/50 | session 1701s
      GP saved 40/50 | session 1721s
      GP saved 40/50 | session 1741s
      GP saved 40/50 | session 1761s
      GP saved 41/50 | session 1781s
      GP saved 41/50 | session 1801s
      GP saved 41/50 | session 1821s
      GP saved 41/50 | session 1841s
      GP saved 41/50 | session 1861s
      GP saved 42/50 | session 1881s
      GP saved 42/50 | session 1901s
      GP saved 42/50 | session 1921s
      GP saved 42/50 | session 1941s
      GP saved 43/50 | session 1961s
      GP saved 43/50 | session 1981s
      GP saved 43/50 | session 2001s
      GP saved 43/50 | session 2021s
      GP saved 43/50 | session 2041s
      GP saved 43/50 | session 2061s
      GP saved 43/50 | session 2081s
      GP saved 43/50 | session 2101s
      GP saved 43/50 | session 2122s
      GP saved 43/50 | session 2142s
      GP saved 44/50 | session 2162s
      GP saved 44/50 | session 2182s
      GP saved 44/50 | session 2202s
      GP saved 44/50 | session 2222s
      GP saved 44/50 | session 2242s
      GP saved 44/50 | session 2262s
      GP saved 44/50 | session 2282s
      GP saved 44/50 | session 2302s
      GP saved 44/50 | session 2322s
      GP saved 44/50 | session 2342s
      GP saved 44/50 | session 2362s
      GP saved 44/50 | session 2382s
      GP saved 44/50 | session 2402s
      GP saved 44/50 | session 2422s
      GP saved 44/50 | session 2442s
      GP saved 44/50 | session 2462s
      GP saved 44/50 | session 2482s
      GP saved 45/50 | session 2502s
      GP saved 45/50 | session 2522s
      GP saved 45/50 | session 2542s
      GP saved 45/50 | session 2562s
      GP saved 45/50 | session 2582s
      GP saved 45/50 | session 2602s
      GP saved 45/50 | session 2622s
      GP saved 45/50 | session 2642s
      GP saved 45/50 | session 2662s
      GP saved 46/50 | session 2682s
      GP saved 46/50 | session 2702s
      GP saved 46/50 | session 2722s
      GP saved 46/50 | session 2742s
      GP saved 46/50 | session 2762s
      GP saved 46/50 | session 2782s
      GP saved 46/50 | session 2802s
      GP saved 46/50 | session 2822s
      GP saved 46/50 | session 2842s
      GP saved 46/50 | session 2862s
      GP saved 47/50 | session 2882s
      GP saved 47/50 | session 2902s
      GP saved 47/50 | session 2922s
      GP saved 47/50 | session 2942s
      GP saved 47/50 | session 2962s
      GP saved 47/50 | session 2982s
      GP saved 48/50 | session 3002s
      GP saved 48/50 | session 3022s
      GP saved 48/50 | session 3042s
      GP saved 48/50 | session 3062s
      GP saved 48/50 | session 3082s
      GP saved 48/50 | session 3102s
      GP saved 49/50 | session 3122s
      GP saved 49/50 | session 3142s
      GP saved 49/50 | session 3162s
      GP saved 49/50 | session 3182s
      GP saved 49/50 | session 3202s
      GP saved 49/50 | session 3222s
      GP saved 49/50 | session 3242s
[DONE] SEARCH D2_01_01 centralized | 3249.8s
[RESULT] D2_01_01 search centralized PASS | fits 4 | primary 15/162
[RUN] EVALUATE D2_01_01 central_gp
[DONE] EVALUATE D2_01_01 central_gp | 16.3s
[RESULT] D2_01_01 evaluate central_gp PASS | fits 4 | primary 16/162
[EXPORT] FedFalsify_E07D2_Partial_Tables.zip | conditions 1/18 | primary 16/162
[RUN] FIT D2_01_01 bfsr_original 0
      Working | 20s elapsed
      Working | 40s elapsed
      Working | 60s elapsed
[DONE] FIT D2_01_01 bfsr_original 0 | 75.9s
[RESULT] D2_01_01 fit bfsr_original 0 FAIL | fits 5 | primary 16/162
[RUN] FIT D2_01_01 bfsr_domain 0
      Working | 20s elapsed
      Working | 40s elapsed
      Working | 60s elapsed
      Working | 80s elapsed
[DONE] FIT D2_01_01 bfsr_domain 0 | 84.7s
[RESULT] D2_01_01 fit bfsr_domain 0 PASS | fits 6 | primary 16/162
[RUN] FIT D2_01_01 bfsr_original 1
      Working | 20s elapsed
[DONE] FIT D2_01_01 bfsr_original 1 | 27.6s
[RESULT] D2_01_01 fit bfsr_original 1 FAIL | fits 7 | primary 16/162
[RUN] FIT D2_01_01 bfsr_domain 1
      Working | 20s elapsed
      Working | 40s elapsed
      Working | 60s elapsed
[DONE] FIT D2_01_01 bfsr_domain 1 | 75.1s
[RESULT] D2_01_01 fit bfsr_domain 1 PASS | fits 8 | primary 16/162
[RUN] EVALUATE D2_01_01 bfsr_original
[DONE] EVALUATE D2_01_01 bfsr_original | 16.4s
[RESULT] D2_01_01 evaluate bfsr_original ALL_CANDIDATES_FAILED | fits 8 | primary 17/162
[RUN] EVALUATE D2_01_01 bfsr_domain
      Working | 20s elapsed
[DONE] EVALUATE D2_01_01 bfsr_domain | 24.5s
[RESULT] D2_01_01 evaluate bfsr_domain PASS | fits 8 | primary 18/162
[RUN] EVALUATE D2_01_01 bfsr_original_screened
[DONE] EVALUATE D2_01_01 bfsr_original_screened | 16.8s
[RESULT] D2_01_01 evaluate bfsr_original_screened ALL_CANDIDATES_FAILED | fits 8 | primary 18/162
[RUN] EVALUATE D2_01_01 bfsr_domain_screened
[DONE] EVALUATE D2_01_01 bfsr_domain_screened | 15.5s
[RESULT] D2_01_01 evaluate bfsr_domain_screened NO_DIAGNOSTIC_QUALIFIED | fits 8 | primary 18/162
[EXPORT] FedFalsify_E07D2_Partial_Tables.zip | conditions 2/18 | primary 18/162
[EXPORT] FedFalsify_E07D2_Partial_Tables.zip | conditions 2/18 | primary 18/162

FINAL STATUS: PARTIAL 
Results folder: /content/drive/MyDrive/FedFalsify/E07D2_expanded_matched_v1
Scientific success is not the same as computational completion. Inspect all failures and diagnostic flags.

```

```
{'state': 'PARTIAL',
 'conditions_committed': 2,
 'conditions_total': 18,
 'primary_evaluations_committed': 18,
 'primary_evaluations_total': 162,
 'primary_successes': 17,
 'sensitivity_evaluations': 4,
 'search_committed': 4,
 'search_total': 36,
 'bayesian_fits_committed': 8,
 'bayesian_fits_planned_for_committed_searches': 8,
 'bayesian_fits_maximum': 288,
 'bayesian_fit_pass': 6,
 'diagnostic_pass': 4,
 'development_only': True,
 'confirmation_seeds_used': False}
```