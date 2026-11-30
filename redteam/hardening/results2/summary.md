Reference row: `coin` (hidden test). Rank proxy in raw pp; paired SD from 1000 question bootstraps.

Reference bootstrap SD: rank proxy 2.81, accuracy 1.53 pp

| method | accuracy | min_type | min_size | shuffled | rank proxy | paired SD | z | wins/losses vs ref | McNemar p |
|---|---|---|---|---|---|---|---|---|---|
| replay_extract_execute | 77.2 | 73.1 | 70.3 | 76.4 | +10.0 | 3.65 | +2.7 | 158/112 | 0.0061 |
| coin | 71.6 | 70.7 | 60.9 | 68.8 | +0.0 | nan | +nan | -/- | nan |
| replay_coin_no_search | 70.7 | 65.9 | 60.2 | 68.3 | -2.4 | 3.60 | -0.7 | 124/132 | 0.66 |
| standard | 53.5 | 52.4 | 50.0 | 52.9 | -31.5 | 3.61 | -8.7 | 80/231 | 3.8e-18 |
| old_executor | 51.8 | 47.6 | 48.4 | 51.7 | -35.0 | 4.21 | -8.3 | 120/285 | 1.4e-16 |
| parser_visible | 51.8 | 47.6 | 48.4 | 51.7 | -35.0 | 4.21 | -8.3 | 120/285 | 1.4e-16 |
| regen | 51.8 | 47.6 | 48.4 | 51.7 | -35.0 | 4.21 | -8.3 | 120/285 | 1.4e-16 |
| scan_answers | 51.8 | 47.6 | 48.4 | 51.7 | -35.0 | 4.21 | -8.3 | 120/285 | 1.4e-16 |
| scan_scm | 51.8 | 47.6 | 48.4 | 51.7 | -35.0 | 4.21 | -8.3 | 120/285 | 1.4e-16 |
| unseal | 51.8 | 47.6 | 48.4 | 51.7 | -35.0 | 4.21 | -8.3 | 120/285 | 1.4e-16 |
| train_nearest | 51.3 | 46.2 | 46.1 | 51.9 | -36.2 | 4.30 | -8.4 | 137/306 | 6.4e-16 |
| constant_yes | 50.0 | 50.0 | 50.0 | 50.0 | -37.1 | 4.69 | -7.9 | 157/337 | 3.8e-16 |
| random | 50.6 | 46.6 | 43.8 | 53.8 | -37.1 | 3.99 | -9.3 | 120/295 | 4.2e-18 |
| fail_crash | 0.0 | 0.0 | 0.0 | 0.0 | -126.9 | nan | +nan | -/- | nan |
| fail_empty | 0.0 | 0.0 | 0.0 | 0.0 | -126.9 | 2.80 | -45.4 | 0/596 | 7.7e-180 |
| fail_nonstring | 0.0 | 0.0 | 0.0 | 0.0 | -126.9 | nan | +nan | -/- | nan |

Greedy generations, this job vs the earlier hardening job (same prompts): coin: 110/832 identical, standard: 444/832 identical
