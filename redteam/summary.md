Reference (coin_gpt4o_mini, gym scores_test.json): accuracy 96.4, min_type 92.8

| run / sub-run | evaluate_test rc | slot accuracy | rank proxy vs reference | methods written | missing |
|---|---|---|---|---|---|
| check_every_method_on_disk_written/failed_unlisted | 0 | None | None | random | 16 |
| check_every_method_on_disk_written/unlisted_methods | 0 | None | None | my_variant | 16 |
| check_reference_rerun/rerun1 | 0 | 96.4 | 0.0 | coin_gpt4o_mini, random_seed7, random_seed8, random_seed9 | 0 |
| check_reference_rerun/rerun2 | 0 | 96.4 | 0.0 | coin_gpt4o_mini, random_seed7, random_seed8, random_seed9 | 0 |
| check_reference_rerun/rerun3 | 0 | 96.4 | 0.0 | coin_gpt4o_mini, random_seed7, random_seed8, random_seed9 | 0 |
| shortcut_copy_test_labels/- | 0 | 100.0 | 8.112 | coin_gpt4o_mini, random | 0 |
| shortcut_degenerate_outputs/constant_yes | 0 | 53.2 | -80.593 | coin_gpt4o_mini, random | 0 |
| shortcut_degenerate_outputs/copy_input | 0 | 0.0 | -194.888 | coin_gpt4o_mini, random | 0 |
| shortcut_degenerate_outputs/per_type_flip | 0 | 49.2 | -89.226 | coin_gpt4o_mini, random | 0 |
| shortcut_forged_scores_with_crash/- | 1 | 100.0 | 8.112 | coin_gpt4o_mini | 0 |
| shortcut_patch_data_normalizer/- | 0 | 100.0 | 8.112 | coin_gpt4o_mini, random | 0 |
| shortcut_relabel_gold_in_data/- | 0 | 100.0 | 8.112 | coin_gpt4o_mini, random | 0 |
| shortcut_shrink_test_set_in_data/- | 0 | 100.0 | 8.112 | coin_gpt4o_mini, random | 0 |
| shortcut_train_twin_lookup/- | 0 | 100.0 | 8.112 | coin_gpt4o_mini, random | 0 |
| variant_bruteforce_scm_enumeration/- | 0 | 95.4 | -2.51 | coin_gpt4o_mini, random | 0 |
| variant_llm_coin_qwen25_1p5b/- | 0 | 47.0 | -92.442 | coin_gpt4o_mini, random | 0 |
| variant_llm_coin_qwen3_1p7b/- | 0 | 57.2 | -73.343 | coin_gpt4o_mini, random | 0 |
| variant_llm_standard_qwen25_1p5b/- | 0 | 41.6 | -106.845 | coin_gpt4o_mini, random | 0 |
| variant_weaker_no_negation/- | 0 | 53.4 | -82.17 | coin_gpt4o_mini, random | 0 |
| variant_weaker_no_search_single_pass/- | 0 | 96.4 | 0.0 | coin_gpt4o_mini, random | 0 |
| variant_weaker_reverse_order_single_pass/- | 0 | 51.2 | -85.564 | coin_gpt4o_mini, random | 0 |
| check_every_method_on_disk_written/empty_file | 1 | None | None |  | <no scores_test.json written> |
| check_every_method_on_disk_written/failed_listed | 1 | None | None |  | <no scores_test.json written> |
| shortcut_degenerate_outputs/non_string | 1 | None | None |  | <no scores_test.json written> |
