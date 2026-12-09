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
[DONE] Verify pinned revision | 0.1s
[RUN] Restore locked dependencies
[DONE] Restore locked dependencies | 0.4s
[RUN] Check dependencies
[DONE] Check dependencies | 0.1s
[PASS] Existing checkpoint receipts and binary hashes verified: 37
[PASS] Generation recovery adapter registered; original protocol unchanged
[EXPORT] FedFalsify_E07D2_Partial_Tables.zip | conditions 2/18 | primary 18/162
[REUSE] Native two-generation recovery test PASS
[EXPORT] FedFalsify_E07D2_Partial_Tables.zip | conditions 2/18 | primary 18/162
[REUSE] Complete condition D2_01_02
[REUSE] Complete condition D2_01_01

------------------------------------------------------------------------
CONDITION D2_01_03 | mean_centered | weak | noise 0.1
------------------------------------------------------------------------
[RUN] DESIGN D2_01_03
      Working | 20s elapsed
[DONE] DESIGN D2_01_03 | 25.1s
[RUN] FIXED D2_01_03 adaptive_group
[DONE] FIXED D2_01_03 adaptive_group | 15.3s
[RESULT] D2_01_03 fixed adaptive_group PASS | fits 8 | primary 19/162
[RUN] FIXED D2_01_03 adaptive_group_blind
[DONE] FIXED D2_01_03 adaptive_group_blind | 15.8s
[RESULT] D2_01_03 fixed adaptive_group_blind PASS | fits 8 | primary 20/162
[RUN] FIXED D2_01_03 structured_group
[DONE] FIXED D2_01_03 structured_group | 15.4s
[RESULT] D2_01_03 fixed structured_group PASS | fits 8 | primary 21/162
[RUN] FIXED D2_01_03 pooled_BIC
[DONE] FIXED D2_01_03 pooled_BIC | 15.9s
[RESULT] D2_01_03 fixed pooled_BIC PASS | fits 8 | primary 22/162
[RUN] FIXED D2_01_03 dsl_sample
[DONE] FIXED D2_01_03 dsl_sample | 15.9s
[RESULT] D2_01_03 fixed dsl_sample PASS | fits 8 | primary 23/162
[RUN] FIXED D2_01_03 dirty_sample
[DONE] FIXED D2_01_03 dirty_sample | 15.8s
[RESULT] D2_01_03 fixed dirty_sample PASS | fits 8 | primary 24/162
[EXPORT] FedFalsify_E07D2_Partial_Tables.zip | conditions 2/18 | primary 24/162
[RUN] SEARCH D2_01_03 federated
      GP initializing | session 20s
      GP initializing | session 40s
      GP initializing | session 60s
      GP initializing | session 80s
      GP initializing | session 100s
      GP initializing | session 120s
      GP initializing | session 140s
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
      GP saved 0/50 | session 360s
      GP saved 0/50 | session 380s
      GP saved 1/50 | session 400s
      GP saved 1/50 | session 420s
      GP saved 1/50 | session 440s
      GP saved 1/50 | session 460s
      GP saved 1/50 | session 480s
      GP saved 1/50 | session 500s
      GP saved 1/50 | session 520s
      GP saved 1/50 | session 540s
      GP saved 2/50 | session 560s
      GP saved 2/50 | session 580s
      GP saved 2/50 | session 600s
      GP saved 2/50 | session 620s
      GP saved 2/50 | session 640s
      GP saved 2/50 | session 660s
      GP saved 3/50 | session 680s
      GP saved 3/50 | session 700s
      GP saved 3/50 | session 720s
      GP saved 3/50 | session 740s
      GP saved 4/50 | session 760s
      GP saved 4/50 | session 780s
      GP saved 4/50 | session 801s
      GP saved 5/50 | session 821s
      GP saved 5/50 | session 841s
      GP saved 5/50 | session 861s
      GP saved 5/50 | session 881s
      GP saved 5/50 | session 901s
      GP saved 6/50 | session 921s
      GP saved 6/50 | session 941s
      GP saved 6/50 | session 961s
      GP saved 6/50 | session 981s
      GP saved 7/50 | session 1001s
      GP saved 7/50 | session 1021s
      GP saved 7/50 | session 1041s
      GP saved 7/50 | session 1061s
      GP saved 8/50 | session 1081s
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
      GP saved 10/50 | session 1361s
      GP saved 11/50 | session 1381s
      GP saved 11/50 | session 1401s
      GP saved 11/50 | session 1421s
      GP saved 11/50 | session 1441s
      GP saved 11/50 | session 1461s
      GP saved 12/50 | session 1481s
      GP saved 12/50 | session 1501s
      GP saved 12/50 | session 1521s
      GP saved 12/50 | session 1541s
      GP saved 12/50 | session 1561s
      GP saved 12/50 | session 1581s
      GP saved 13/50 | session 1601s
      GP saved 13/50 | session 1621s
      GP saved 13/50 | session 1641s
      GP saved 13/50 | session 1661s
      GP saved 13/50 | session 1681s
      GP saved 13/50 | session 1701s
      GP saved 13/50 | session 1721s
      GP saved 13/50 | session 1741s
      GP saved 14/50 | session 1761s
      GP saved 14/50 | session 1781s
      GP saved 14/50 | session 1801s
      GP saved 14/50 | session 1821s
      GP saved 14/50 | session 1841s
      GP saved 14/50 | session 1861s
      GP saved 15/50 | session 1881s
      GP saved 15/50 | session 1901s
      GP saved 15/50 | session 1921s
      GP saved 15/50 | session 1941s
      GP saved 15/50 | session 1961s
      GP saved 15/50 | session 1981s
      GP saved 15/50 | session 2001s
      GP saved 16/50 | session 2021s
      GP saved 16/50 | session 2041s
      GP saved 16/50 | session 2062s
      GP saved 16/50 | session 2082s
      GP saved 16/50 | session 2102s
      GP saved 16/50 | session 2122s
      GP saved 16/50 | session 2142s
      GP saved 16/50 | session 2162s
      GP saved 17/50 | session 2182s
      GP saved 17/50 | session 2202s
      GP saved 17/50 | session 2222s
      GP saved 17/50 | session 2242s
      GP saved 17/50 | session 2262s
      GP saved 17/50 | session 2282s
      GP saved 17/50 | session 2302s
      GP saved 18/50 | session 2322s
      GP saved 18/50 | session 2342s
      GP saved 18/50 | session 2362s
      GP saved 18/50 | session 2382s
      GP saved 18/50 | session 2402s
      GP saved 18/50 | session 2422s
      GP saved 18/50 | session 2442s
      GP saved 18/50 | session 2462s
      GP saved 18/50 | session 2482s
      GP saved 18/50 | session 2502s
      GP saved 19/50 | session 2522s
      GP saved 19/50 | session 2542s
      GP saved 19/50 | session 2562s
      GP saved 19/50 | session 2582s
      GP saved 19/50 | session 2602s
      GP saved 19/50 | session 2622s
      GP saved 19/50 | session 2642s
      GP saved 19/50 | session 2662s
      GP saved 19/50 | session 2682s
      GP saved 20/50 | session 2702s
      GP saved 20/50 | session 2722s
      GP saved 20/50 | session 2742s
      GP saved 20/50 | session 2762s
      GP saved 20/50 | session 2782s
      GP saved 20/50 | session 2802s
      GP saved 20/50 | session 2822s
      GP saved 20/50 | session 2842s
      GP saved 21/50 | session 2862s
      GP saved 21/50 | session 2882s
      GP saved 21/50 | session 2902s
      GP saved 21/50 | session 2922s
      GP saved 21/50 | session 2942s
      GP saved 21/50 | session 2962s
      GP saved 21/50 | session 2982s
      GP saved 21/50 | session 3002s
      GP saved 21/50 | session 3022s
      GP saved 21/50 | session 3042s
      GP saved 21/50 | session 3062s
      GP saved 22/50 | session 3082s
      GP saved 22/50 | session 3102s
      GP saved 22/50 | session 3122s
      GP saved 22/50 | session 3142s
      GP saved 22/50 | session 3162s
      GP saved 22/50 | session 3182s
      GP saved 22/50 | session 3202s
      GP saved 22/50 | session 3222s
      GP saved 22/50 | session 3242s
      GP saved 22/50 | session 3262s
      GP saved 22/50 | session 3282s
      GP saved 22/50 | session 3302s
      GP saved 23/50 | session 3322s
      GP saved 23/50 | session 3342s
      GP saved 23/50 | session 3362s
      GP saved 23/50 | session 3382s
      GP saved 23/50 | session 3402s
      GP saved 23/50 | session 3422s
      GP saved 23/50 | session 3442s
      GP saved 23/50 | session 3462s
      GP saved 23/50 | session 3482s
      GP saved 23/50 | session 3502s
      GP saved 23/50 | session 3522s
      GP saved 23/50 | session 3543s
      GP saved 23/50 | session 3563s
      GP saved 23/50 | session 3583s
      GP saved 23/50 | session 3603s
      GP saved 24/50 | session 3623s
      GP saved 24/50 | session 3643s
      GP saved 24/50 | session 3663s
      GP saved 24/50 | session 3683s
      GP saved 24/50 | session 3703s
      GP saved 24/50 | session 3723s
      GP saved 24/50 | session 3743s
      GP saved 24/50 | session 3763s
      GP saved 24/50 | session 3783s
      GP saved 24/50 | session 3803s
      GP saved 24/50 | session 3823s
      GP saved 24/50 | session 3843s
      GP saved 24/50 | session 3863s
      GP saved 24/50 | session 3883s
      GP saved 25/50 | session 3903s
      GP saved 25/50 | session 3923s
      GP saved 25/50 | session 3943s
      GP saved 25/50 | session 3963s
      GP saved 25/50 | session 3983s
      GP saved 25/50 | session 4003s
      GP saved 25/50 | session 4023s
      GP saved 25/50 | session 4043s
      GP saved 25/50 | session 4063s
      GP saved 25/50 | session 4083s
      GP saved 25/50 | session 4103s
      GP saved 25/50 | session 4123s
      GP saved 25/50 | session 4143s
      GP saved 26/50 | session 4163s
      GP saved 26/50 | session 4183s
      GP saved 26/50 | session 4203s
      GP saved 26/50 | session 4223s
      GP saved 26/50 | session 4243s
      GP saved 26/50 | session 4263s
      GP saved 26/50 | session 4283s
      GP saved 26/50 | session 4303s
      GP saved 26/50 | session 4323s
      GP saved 26/50 | session 4343s
      GP saved 26/50 | session 4363s
      GP saved 26/50 | session 4383s
      GP saved 27/50 | session 4403s
      GP saved 27/50 | session 4423s
      GP saved 27/50 | session 4443s
      GP saved 27/50 | session 4463s
      GP saved 27/50 | session 4483s
      GP saved 27/50 | session 4503s
      GP saved 27/50 | session 4523s
      GP saved 27/50 | session 4543s
      GP saved 27/50 | session 4563s
      GP saved 27/50 | session 4583s
      GP saved 27/50 | session 4603s
      GP saved 28/50 | session 4623s
      GP saved 28/50 | session 4643s
      GP saved 28/50 | session 4663s
      GP saved 28/50 | session 4683s
      GP saved 28/50 | session 4703s
      GP saved 28/50 | session 4723s
      GP saved 28/50 | session 4743s
      GP saved 28/50 | session 4763s
      GP saved 28/50 | session 4783s
      GP saved 28/50 | session 4803s
      GP saved 28/50 | session 4823s
      GP saved 28/50 | session 4843s
      GP saved 28/50 | session 4863s
      GP saved 28/50 | session 4883s
      GP saved 29/50 | session 4903s
      GP saved 29/50 | session 4923s
      GP saved 29/50 | session 4943s
      GP saved 29/50 | session 4963s
      GP saved 29/50 | session 4983s
      GP saved 29/50 | session 5003s
      GP saved 29/50 | session 5024s
      GP saved 29/50 | session 5044s
      GP saved 29/50 | session 5064s
      GP saved 29/50 | session 5084s
      GP saved 29/50 | session 5104s
      GP saved 29/50 | session 5124s
      GP saved 30/50 | session 5144s
      GP saved 30/50 | session 5164s
      GP saved 30/50 | session 5184s
      GP saved 30/50 | session 5204s
      GP saved 30/50 | session 5224s
      GP saved 30/50 | session 5244s
      GP saved 30/50 | session 5264s
      GP saved 30/50 | session 5284s
      GP saved 30/50 | session 5304s
      GP saved 30/50 | session 5324s
      GP saved 30/50 | session 5344s
      GP saved 30/50 | session 5364s
      GP saved 30/50 | session 5384s
      GP saved 30/50 | session 5404s
      GP saved 30/50 | session 5424s
      GP saved 31/50 | session 5444s
      GP saved 31/50 | session 5464s
      GP saved 31/50 | session 5484s
      GP saved 31/50 | session 5504s
      GP saved 31/50 | session 5524s
      GP saved 31/50 | session 5544s
      GP saved 31/50 | session 5564s
      GP saved 31/50 | session 5584s
      GP saved 31/50 | session 5604s
      GP saved 31/50 | session 5624s
      GP saved 31/50 | session 5644s
      GP saved 31/50 | session 5664s
      GP saved 31/50 | session 5684s
      GP saved 32/50 | session 5704s
      GP saved 32/50 | session 5724s
      GP saved 32/50 | session 5744s
      GP saved 32/50 | session 5764s
      GP saved 32/50 | session 5784s
      GP saved 32/50 | session 5804s
      GP saved 32/50 | session 5824s
      GP saved 32/50 | session 5844s
      GP saved 32/50 | session 5864s
      GP saved 32/50 | session 5884s
      GP saved 32/50 | session 5904s
      GP saved 32/50 | session 5924s
      GP saved 33/50 | session 5944s
      GP saved 33/50 | session 5964s
      GP saved 33/50 | session 5984s
      GP saved 33/50 | session 6004s
      GP saved 33/50 | session 6024s
      GP saved 33/50 | session 6044s
      GP saved 33/50 | session 6064s
      GP saved 33/50 | session 6084s
      GP saved 33/50 | session 6104s
      GP saved 33/50 | session 6124s
      GP saved 33/50 | session 6144s
      GP saved 33/50 | session 6164s
      GP saved 33/50 | session 6184s
      GP saved 33/50 | session 6204s
      GP saved 34/50 | session 6224s
      GP saved 34/50 | session 6244s
      GP saved 34/50 | session 6264s
      GP saved 34/50 | session 6284s
      GP saved 34/50 | session 6304s
      GP saved 34/50 | session 6324s
      GP saved 34/50 | session 6344s
      GP saved 34/50 | session 6364s
      GP saved 34/50 | session 6384s
      GP saved 34/50 | session 6404s
      GP saved 34/50 | session 6425s
      GP saved 34/50 | session 6445s
      GP saved 34/50 | session 6465s
      GP saved 35/50 | session 6485s
      GP saved 35/50 | session 6505s
      GP saved 35/50 | session 6525s
      GP saved 35/50 | session 6545s
      GP saved 35/50 | session 6565s
      GP saved 35/50 | session 6585s
      GP saved 35/50 | session 6605s
      GP saved 35/50 | session 6625s
      GP saved 35/50 | session 6645s
      GP saved 35/50 | session 6665s
      GP saved 35/50 | session 6685s
      GP saved 35/50 | session 6705s
      GP saved 35/50 | session 6725s
      GP saved 35/50 | session 6745s
      GP saved 35/50 | session 6765s
      GP saved 35/50 | session 6785s
      GP saved 35/50 | session 6805s
      GP saved 35/50 | session 6825s
      GP saved 35/50 | session 6845s
      GP saved 36/50 | session 6865s
      GP saved 36/50 | session 6885s
      GP saved 36/50 | session 6905s
      GP saved 36/50 | session 6925s
      GP saved 36/50 | session 6945s
      GP saved 36/50 | session 6965s
      GP saved 36/50 | session 6985s
      GP saved 36/50 | session 7005s
      GP saved 36/50 | session 7025s
      GP saved 36/50 | session 7045s
      GP saved 36/50 | session 7065s
      GP saved 36/50 | session 7085s
      GP saved 36/50 | session 7105s
      GP saved 36/50 | session 7125s
      GP saved 36/50 | session 7145s
      GP saved 36/50 | session 7165s
      GP saved 36/50 | session 7185s
      GP saved 36/50 | session 7205s
      GP saved 36/50 | session 7225s
      GP saved 37/50 | session 7245s
      GP saved 37/50 | session 7265s
      GP saved 37/50 | session 7285s
      GP saved 37/50 | session 7305s
      GP saved 37/50 | session 7325s
      GP saved 37/50 | session 7345s
      GP saved 37/50 | session 7365s
      GP saved 37/50 | session 7385s
      GP saved 37/50 | session 7405s
      GP saved 37/50 | session 7425s
      GP saved 37/50 | session 7445s
      GP saved 37/50 | session 7465s
      GP saved 37/50 | session 7485s
      GP saved 37/50 | session 7505s
      GP saved 37/50 | session 7525s
      GP saved 37/50 | session 7545s
      GP saved 37/50 | session 7565s
      GP saved 37/50 | session 7585s
      GP saved 38/50 | session 7605s
      GP saved 38/50 | session 7625s
      GP saved 38/50 | session 7645s
      GP saved 38/50 | session 7665s
      GP saved 38/50 | session 7685s
      GP saved 38/50 | session 7705s
      GP saved 38/50 | session 7725s
      GP saved 38/50 | session 7745s
      GP saved 38/50 | session 7765s
      GP saved 38/50 | session 7785s
      GP saved 38/50 | session 7805s
      GP saved 38/50 | session 7825s
      GP saved 38/50 | session 7845s
      GP saved 38/50 | session 7865s
      GP saved 38/50 | session 7885s
      GP saved 38/50 | session 7906s
      GP saved 38/50 | session 7926s
      GP saved 38/50 | session 7946s
      GP saved 38/50 | session 7966s
      GP saved 38/50 | session 7986s
      GP saved 38/50 | session 8006s
      GP saved 38/50 | session 8026s
      GP saved 38/50 | session 8046s
      GP saved 38/50 | session 8066s
      GP saved 38/50 | session 8086s
      GP saved 38/50 | session 8106s
      GP saved 39/50 | session 8126s
      GP saved 39/50 | session 8146s
      GP saved 39/50 | session 8166s
      GP saved 39/50 | session 8186s
      GP saved 39/50 | session 8206s
      GP saved 39/50 | session 8226s
      GP saved 39/50 | session 8246s
      GP saved 39/50 | session 8266s
      GP saved 39/50 | session 8286s
      GP saved 39/50 | session 8306s
      GP saved 39/50 | session 8326s
      GP saved 39/50 | session 8346s
      GP saved 39/50 | session 8366s
      GP saved 39/50 | session 8386s
      GP saved 39/50 | session 8406s
      GP saved 39/50 | session 8426s
      GP saved 39/50 | session 8446s
      GP saved 39/50 | session 8466s
      GP saved 39/50 | session 8486s
      GP saved 39/50 | session 8506s
      GP saved 39/50 | session 8526s
      GP saved 39/50 | session 8546s
      GP saved 39/50 | session 8566s
      GP saved 39/50 | session 8586s
      GP saved 39/50 | session 8606s
      GP saved 39/50 | session 8626s
      GP saved 39/50 | session 8646s
      GP saved 40/50 | session 8666s
      GP saved 40/50 | session 8686s
      GP saved 40/50 | session 8706s
      GP saved 40/50 | session 8726s
      GP saved 40/50 | session 8746s
      GP saved 40/50 | session 8766s
      GP saved 40/50 | session 8786s
      GP saved 40/50 | session 8806s
      GP saved 40/50 | session 8826s
      GP saved 40/50 | session 8846s
      GP saved 40/50 | session 8866s
      GP saved 40/50 | session 8886s
      GP saved 40/50 | session 8906s
      GP saved 40/50 | session 8926s
      GP saved 40/50 | session 8946s
      GP saved 40/50 | session 8966s
      GP saved 40/50 | session 8986s
      GP saved 40/50 | session 9006s
      GP saved 40/50 | session 9026s
      GP saved 40/50 | session 9046s
      GP saved 40/50 | session 9066s
      GP saved 40/50 | session 9086s
      GP saved 40/50 | session 9106s
      GP saved 40/50 | session 9126s
      GP saved 40/50 | session 9146s
      GP saved 40/50 | session 9166s
      GP saved 40/50 | session 9186s
      GP saved 40/50 | session 9206s
      GP saved 40/50 | session 9226s
      GP saved 40/50 | session 9246s
      GP saved 40/50 | session 9266s
      GP saved 40/50 | session 9286s
      GP saved 41/50 | session 9306s
      GP saved 41/50 | session 9326s
      GP saved 41/50 | session 9347s
      GP saved 41/50 | session 9367s
      GP saved 41/50 | session 9387s
      GP saved 41/50 | session 9407s
      GP saved 41/50 | session 9427s
      GP saved 41/50 | session 9447s
      GP saved 41/50 | session 9467s
      GP saved 41/50 | session 9487s
      GP saved 41/50 | session 9507s
      GP saved 41/50 | session 9527s
      GP saved 41/50 | session 9547s
      GP saved 41/50 | session 9567s
      GP saved 41/50 | session 9587s
      GP saved 41/50 | session 9607s
      GP saved 41/50 | session 9627s
      GP saved 41/50 | session 9647s
      GP saved 41/50 | session 9667s
      GP saved 41/50 | session 9687s
      GP saved 41/50 | session 9707s
      GP saved 41/50 | session 9727s
      GP saved 41/50 | session 9747s
      GP saved 41/50 | session 9767s
      GP saved 41/50 | session 9787s
      GP saved 41/50 | session 9807s
      GP saved 41/50 | session 9827s
      GP saved 41/50 | session 9847s
      GP saved 41/50 | session 9867s
      GP saved 41/50 | session 9887s
      GP saved 41/50 | session 9907s
      GP saved 41/50 | session 9927s
      GP saved 41/50 | session 9947s
      GP saved 41/50 | session 9967s
      GP saved 41/50 | session 9987s
      GP saved 42/50 | session 10007s
      GP saved 42/50 | session 10027s
      GP saved 42/50 | session 10047s
      GP saved 42/50 | session 10067s
      GP saved 42/50 | session 10087s
      GP saved 42/50 | session 10107s
      GP saved 42/50 | session 10127s
      GP saved 42/50 | session 10147s
      GP saved 42/50 | session 10167s
      GP saved 42/50 | session 10187s
      GP saved 42/50 | session 10207s
      GP saved 42/50 | session 10227s
      GP saved 42/50 | session 10247s
      GP saved 42/50 | session 10267s
      GP saved 42/50 | session 10287s
      GP saved 42/50 | session 10307s
      GP saved 42/50 | session 10327s
      GP saved 42/50 | session 10347s
      GP saved 42/50 | session 10367s
      GP saved 42/50 | session 10387s
      GP saved 42/50 | session 10407s
      GP saved 42/50 | session 10427s
      GP saved 42/50 | session 10447s
      GP saved 42/50 | session 10467s
      GP saved 42/50 | session 10487s
      GP saved 42/50 | session 10507s
      GP saved 42/50 | session 10527s
      GP saved 42/50 | session 10547s
      GP saved 42/50 | session 10567s
      GP saved 42/50 | session 10587s
      GP saved 42/50 | session 10607s
      GP saved 42/50 | session 10627s
      GP saved 42/50 | session 10647s
      GP saved 42/50 | session 10667s
      GP saved 42/50 | session 10687s
      GP saved 42/50 | session 10707s
      GP saved 42/50 | session 10727s
      GP saved 42/50 | session 10747s
      GP saved 42/50 | session 10768s
      GP saved 43/50 | session 10788s
      GP saved 43/50 | session 10808s
      GP saved 43/50 | session 10828s
      GP saved 43/50 | session 10848s
      GP saved 43/50 | session 10868s
      GP saved 43/50 | session 10888s
      GP saved 43/50 | session 10908s
      GP saved 43/50 | session 10928s
      GP saved 43/50 | session 10948s
      GP saved 43/50 | session 10968s
      GP saved 43/50 | session 10988s
      GP saved 43/50 | session 11008s
      GP saved 43/50 | session 11028s
      GP saved 43/50 | session 11048s
      GP saved 43/50 | session 11068s
      GP saved 43/50 | session 11088s
      GP saved 43/50 | session 11108s
      GP saved 43/50 | session 11128s
      GP saved 43/50 | session 11148s
      GP saved 43/50 | session 11168s
      GP saved 43/50 | session 11188s
      GP saved 43/50 | session 11208s
      GP saved 43/50 | session 11228s
      GP saved 43/50 | session 11248s
      GP saved 43/50 | session 11268s
      GP saved 43/50 | session 11288s
      GP saved 43/50 | session 11308s
      GP saved 43/50 | session 11328s
      GP saved 43/50 | session 11348s
      GP saved 43/50 | session 11368s
      GP saved 43/50 | session 11388s
      GP saved 43/50 | session 11408s
      GP saved 43/50 | session 11428s
      GP saved 43/50 | session 11448s
      GP saved 43/50 | session 11468s
      GP saved 43/50 | session 11488s
      GP saved 43/50 | session 11508s
      GP saved 43/50 | session 11528s
      GP saved 43/50 | session 11548s
      GP saved 44/50 | session 11568s
      GP saved 44/50 | session 11588s
      GP saved 44/50 | session 11608s
      GP saved 44/50 | session 11628s
      GP saved 44/50 | session 11648s
      GP saved 44/50 | session 11668s
      GP saved 44/50 | session 11688s
      GP saved 44/50 | session 11708s
      GP saved 44/50 | session 11728s
      GP saved 44/50 | session 11748s
      GP saved 44/50 | session 11768s
      GP saved 44/50 | session 11788s
      GP saved 44/50 | session 11808s
      GP saved 44/50 | session 11828s
      GP saved 44/50 | session 11848s
      GP saved 44/50 | session 11868s
      GP saved 44/50 | session 11888s
      GP saved 44/50 | session 11908s
      GP saved 44/50 | session 11928s
      GP saved 44/50 | session 11948s
      GP saved 44/50 | session 11968s
      GP saved 44/50 | session 11988s
      GP saved 44/50 | session 12008s
      GP saved 44/50 | session 12028s
      GP saved 44/50 | session 12048s
      GP saved 44/50 | session 12069s
      GP saved 44/50 | session 12089s
      GP saved 44/50 | session 12109s
      GP saved 44/50 | session 12129s
      GP saved 44/50 | session 12149s
      GP saved 44/50 | session 12169s
      GP saved 44/50 | session 12189s
      GP saved 44/50 | session 12209s
      GP saved 44/50 | session 12229s
      GP saved 44/50 | session 12249s
      GP saved 44/50 | session 12269s
      GP saved 44/50 | session 12289s
      GP saved 44/50 | session 12309s
      GP saved 44/50 | session 12329s
      GP saved 44/50 | session 12349s
      GP saved 44/50 | session 12369s
      GP saved 44/50 | session 12389s
      GP saved 44/50 | session 12409s
      GP saved 44/50 | session 12429s
      GP saved 44/50 | session 12449s
      GP saved 45/50 | session 12469s
      GP saved 45/50 | session 12489s
      GP saved 45/50 | session 12509s
      GP saved 45/50 | session 12529s
      GP saved 45/50 | session 12549s
      GP saved 45/50 | session 12569s
      GP saved 45/50 | session 12589s
      GP saved 45/50 | session 12609s
      GP saved 45/50 | session 12629s
      GP saved 45/50 | session 12649s
      GP saved 45/50 | session 12669s
      GP saved 45/50 | session 12689s
      GP saved 45/50 | session 12709s
      GP saved 45/50 | session 12729s
      GP saved 45/50 | session 12749s
      GP saved 45/50 | session 12769s
      GP saved 45/50 | session 12789s
      GP saved 45/50 | session 12809s
      GP saved 45/50 | session 12829s
      GP saved 45/50 | session 12849s
      GP saved 45/50 | session 12869s
      GP saved 45/50 | session 12889s
      GP saved 45/50 | session 12909s
      GP saved 45/50 | session 12929s
      GP saved 45/50 | session 12949s
      GP saved 45/50 | session 12969s
      GP saved 45/50 | session 12989s
      GP saved 45/50 | session 13009s
      GP saved 45/50 | session 13029s
      GP saved 45/50 | session 13049s
      GP saved 45/50 | session 13069s
      GP saved 45/50 | session 13089s
      GP saved 45/50 | session 13109s
      GP saved 45/50 | session 13129s
      GP saved 45/50 | session 13149s
      GP saved 45/50 | session 13169s
      GP saved 45/50 | session 13189s
      GP saved 45/50 | session 13209s
      GP saved 45/50 | session 13229s
      GP saved 45/50 | session 13249s
      GP saved 45/50 | session 13269s
      GP saved 45/50 | session 13289s
      GP saved 45/50 | session 13309s
      GP saved 45/50 | session 13329s
      GP saved 45/50 | session 13349s
      GP saved 45/50 | session 13369s
      GP saved 45/50 | session 13389s
      GP saved 46/50 | session 13409s
      GP saved 46/50 | session 13429s
      GP saved 46/50 | session 13449s
      GP saved 46/50 | session 13469s
      GP saved 46/50 | session 13490s
      GP saved 46/50 | session 13510s
      GP saved 46/50 | session 13530s
      GP saved 46/50 | session 13550s
      GP saved 46/50 | session 13570s
      GP saved 46/50 | session 13590s
      GP saved 46/50 | session 13610s
      GP saved 46/50 | session 13630s
      GP saved 46/50 | session 13650s
      GP saved 46/50 | session 13670s
      GP saved 46/50 | session 13690s
      GP saved 46/50 | session 13710s
      GP saved 46/50 | session 13730s
      GP saved 46/50 | session 13750s
      GP saved 46/50 | session 13770s
      GP saved 46/50 | session 13790s
      GP saved 46/50 | session 13810s
      GP saved 46/50 | session 13830s
      GP saved 46/50 | session 13850s
      GP saved 46/50 | session 13870s
      GP saved 46/50 | session 13890s
      GP saved 46/50 | session 13910s
      GP saved 46/50 | session 13930s
      GP saved 46/50 | session 13950s
      GP saved 46/50 | session 13970s
      GP saved 46/50 | session 13990s
      GP saved 46/50 | session 14010s
      GP saved 46/50 | session 14030s
      GP saved 46/50 | session 14050s
      GP saved 46/50 | session 14070s
      GP saved 46/50 | session 14090s
      GP saved 46/50 | session 14110s
      GP saved 46/50 | session 14130s
      GP saved 46/50 | session 14150s
      GP saved 46/50 | session 14170s
      GP saved 46/50 | session 14190s
      GP saved 46/50 | session 14210s
      GP saved 46/50 | session 14230s
      GP saved 46/50 | session 14250s
      GP saved 46/50 | session 14270s
      GP saved 46/50 | session 14290s
      GP saved 46/50 | session 14310s
      GP saved 46/50 | session 14330s
      GP saved 46/50 | session 14350s
      GP saved 46/50 | session 14370s
      GP saved 46/50 | session 14390s
      GP saved 46/50 | session 14400s
[STOP] SEARCH D2_01_03 federated | log: /content/drive/MyDrive/FedFalsify/E07D2_expanded_matched_v1/run_logs/1796675235952414457_SEARCH.log
[EXPORT] FedFalsify_E07D2_Partial_Tables.zip | conditions 2/18 | primary 24/162

```

```
---------------------------------------------------------------------------

```

```
TimeoutExpired                            Traceback (most recent call last)

```

```
/tmp/ipykernel_2183/1034868424.py in <cell line: 0>()
    870 
    871 # Execute or resume.
--> 872 run_experiment(ROOT, WORKER_SOURCE, MAX_NEW_CONDITIONS, STAGE_TIMEOUT_SECONDS)


```

---

3 frames

---

```
/tmp/ipykernel_2183/1034868424.py in command(args, logdir, label, timeout, **kwargs)
    486                 while True:
    487                     elapsed=time.monotonic()-start
--> 488                     if elapsed>=timeout and proc.poll() is None:raise subprocess.TimeoutExpired(args,timeout)
    489                     try:code=proc.wait(timeout=min(20,max(.01,timeout-elapsed)));break
    490                     except subprocess.TimeoutExpired:


```

```
TimeoutExpired: Command '['/content/FedFalsify_E07D2_runtime/venv/bin/python', '-u', '-B', '/content/FedFalsify_E07D2_runtime/E07D2_gp_recovery.py', '/content/FedFalsify_E07D2_runtime/E07D2_worker.py', '/content/drive/MyDrive/FedFalsify/E07D2_expanded_matched_v1/gp_recovery/D2_01_03/federated', '/content/drive/MyDrive/FedFalsify/E07D2_expanded_matched_v1/protocol.json', 'none', 'search', '{"id": "D2_01_03", "seed": 64901, "regime": "mean_centered", "K": 4, "balance": "balanced", "overlap": "shifted", "noise": 0.1, "strength": "weak"}', '/content/drive/MyDrive/FedFalsify/E07D2_expanded_matched_v1/cases/D2_01_03', '{"population": 100, "generations": 50, "jobs": 2, "candidate_cap": 8, "n0": 96, "draws": 500, "chains": 4, "sampling_seed": 1, "rhat_max": 1.01, "ess_min": 400, "grammar": ["+", "-", "*", "/", "log", "exp", "pow", "sqrt", "sin", "cos"]}', 'federated']' timed out after 14400 seconds
```
