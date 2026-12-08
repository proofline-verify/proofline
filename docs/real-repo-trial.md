# Real-repository trial (2026-12-08)

Proofline was run on real commits of four small public C libraries: [cJSON](https://github.com/DaveGamble/cJSON) (MIT), [jsmn](https://github.com/zserge/jsmn) (MIT), [inih](https://github.com/benhoyt/inih) (BSD-3), [sds](https://github.com/antirez/sds) (BSD-2). For each commit: a clone checked out at the commit (as a developer's working tree would be), then

```
docker run --rm --network none -v "$PWD:/repo:ro" proofline check --base COMMIT~1 --head COMMIT
```

with the image built from this repository's Dockerfile (clang 18.1.3, CBMC 5.95.1, no Alive2) and default settings. None of the libraries' build scripts were run. Times are wall-clock for the whole command, including container start. Commits were picked as small non-merge commits touching a `.c` file, not for being easy or hard.

## Summary

| Commit | Subject | Wall | Result |
|---|---|---|---|
| [sds efd073c](https://github.com/antirez/sds/commit/efd073c) | Don't check for impossible string size in 32 bit systems. | 22.4 s | 1 different, 1 inconclusive |
| [sds c4bb042](https://github.com/antirez/sds/commit/c4bb042) | Merge fixes from Redis. | 7.7 s | 2 unsupported |
| [sds 6fa721c](https://github.com/antirez/sds/commit/6fa721c) | Fix NULL pointer issue | 4.0 s | 1 unsupported |
| [sds be182cb](https://github.com/antirez/sds/commit/be182cb) | Improve sdscatfmt() efficiency. | 3.4 s | 1 unsupported |
| [cJSON 744e473](https://github.com/DaveGamble/cJSON/commit/744e473) | fix: remove redundant condition (#605) | 14.0 s | 1 unsupported |
| [cJSON 12c4bf1](https://github.com/DaveGamble/cJSON/commit/12c4bf1) | Wrong counter increment | 8.2 s | 1 unsupported |
| [cJSON 766dd9d](https://github.com/DaveGamble/cJSON/commit/766dd9d) | Fix a null pointer crash in cJSON_ReplaceItemViaPointer (#726) | 8.8 s | 1 unsupported |
| [cJSON d321fa9](https://github.com/DaveGamble/cJSON/commit/d321fa9) | fix: print int without decimal places (#630) | 6.8 s | 1 unsupported |
| [cJSON a78d975](https://github.com/DaveGamble/cJSON/commit/a78d975) | cJSON_DetachItemViaPointer: added test and fix for check for null in item->prev | 202.9 s | 1 unsupported (plus 18 changed test functions in tests/misc_tests.c: 16 unsupported, 1 inconclusive, 1 added) |
| [jsmn 824d9a7](https://github.com/zserge/jsmn/commit/824d9a7) | applied fix from wireshark | 5.8 s | 1 unsupported |
| [jsmn 86350f2](https://github.com/zserge/jsmn/commit/86350f2) | a proper fix for signed comparison | 4.8 s | 1 unsupported |
| [jsmn edd7518](https://github.com/zserge/jsmn/commit/edd7518) | fixed return value on incremental parting | 4.4 s | 1 unsupported |
| [jsmn 4ce4404](https://github.com/zserge/jsmn/commit/4ce4404) | Seems to actually fix zserge/jsmn#81 | 1.6 s | no changed function after preprocessing (change inside an inactive `#if`) |
| [inih cd5f939](https://github.com/benhoyt/inih/commit/cd5f939) | swap rstrip and lskip to reduce execution time of strlen() (#177) | 5.5 s | 1 unsupported |
| [inih 0a87bf1](https://github.com/benhoyt/inih/commit/0a87bf1) | Fix possible int overflow in reader cb (#88) | 4.9 s | 1 unsupported |
| [inih 7947172](https://github.com/benhoyt/inih/commit/7947172) | Skip truncated line when INI_STOP_ON_FIRST_ERROR is set (#233) | 2.9 s | no changed function after preprocessing (change inside an inactive `#if`) |

Library functions: 16 checked; 1 `different`, 1 `inconclusive`, 14 `unsupported`. Reasons for `unsupported`: linked-struct parameters (`cJSON *`, 5), a struct-pointer parameter (`jsmntok_t *`, 3; cause not yet investigated), a function-pointer parameter (inih, 2), a `void *` parameter, a `char *` return, a variadic function, and one CBMC front-end error (sds `sdsIncrLen` at c4bb042).

With the build's macros the two `#if`-only commits are analysed, but are `unsupported` for the same reasons:

```
$ proofline check --base 4ce4404~1 --head 4ce4404 -DJSMN_PARENT_LINKS
## Proofline equivalence check
`4ce4404~1` → `4ce4404`: 1 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 0 inconclusive, 1 not checked.
| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ➖ | jsmn.c | `jsmn_parse` | unsupported | parameter type not modelled: jsmntok_t * |
[wall 1s]
$ proofline check --base 7947172~1 --head 7947172 -DINI_STOP_ON_FIRST_ERROR=1
## Proofline equivalence check
`7947172~1` → `7947172`: 1 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 0 inconclusive, 1 not checked.
| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ➖ | ini.c | `ini_parse_stream` | unsupported | parameter type not modelled: char *(*)(char *, int, void *) |
[wall 3s]
```

This trial found two bugs, both fixed in the same change. They affected any file that includes glibc headers or uses `static inline`. CBMC now preprocesses the raw sources itself, and the rewrite's `static inline` function gets an external definition. Before the fix the sds `sdsReqType` result was `unsupported` (`cbmc front end: CONVERSION ERROR`).

Known issues seen here, not yet fixed: the type text `struct struct ... cJSON *` in notes is garbled (the linked struct would be unsupported anyway). Headers are read from the working tree, not from each revision, so checking an old commit against a newer header can fail to preprocess (cJSON's header/source version check does this).

## Verbatim reports

The footer line every report ends with is omitted.

### sds efd073c

```
$ proofline check --base efd073c~1 --head efd073c    # sds: efd073c 2016-09-01 Don't check for impossible string size in 32 bit systems.
## Proofline equivalence check

`efd073c~1` → `efd073c`: 2 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **1 behaviour change(s) confirmed by native execution**, 1 inconclusive, 0 not checked.

| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ❔ | sds.c | `sdsIncrLen` | inconclusive | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (pointer inputs need more than 4 elements) |
| ❌ | sds.c | `sdsReqType` | different | `string_size=4294967295`: differs in return value |


[exit 1, wall 22.4s]
```

### sds c4bb042

```
$ proofline check --base c4bb042~1 --head c4bb042    # sds: c4bb042 2019-07-30 Merge fixes from Redis.
## Proofline equivalence check

`c4bb042~1` → `c4bb042`: 2 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 0 inconclusive, 2 not checked.

| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ➖ | sds.c | `sdsIncrLen` | unsupported | cbmc front end: CONVERSION ERROR |
| ➖ | sds.c | `sdsRemoveFreeSpace` | unsupported | return type not modelled: char * |


[exit 0, wall 7.7s]
```

### sds 6fa721c

```
$ proofline check --base 6fa721c~1 --head 6fa721c    # sds: 6fa721c 2019-09-26 Fix NULL pointer issue
## Proofline equivalence check

`6fa721c~1` → `6fa721c`: 1 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 0 inconclusive, 1 not checked.

| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ➖ | sds.c | `sdsnewlen` | unsupported | parameter type not modelled: const void * |


[exit 0, wall 4.0s]
```

### sds be182cb

```
$ proofline check --base be182cb~1 --head be182cb    # sds: be182cb 2019-11-26 Improve sdscatfmt() efficiency.
## Proofline equivalence check

`be182cb~1` → `be182cb`: 1 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 0 inconclusive, 1 not checked.

| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ➖ | sds.c | `sdscatfmt` | unsupported | variadic function |


[exit 0, wall 3.4s]
```

### cJSON 744e473

```
$ proofline check --base 744e473~1 --head 744e473    # cJSON: 744e473 2021-08-25 fix: remove redundant condition (#605)
## Proofline equivalence check

`744e473~1` → `744e473`: 1 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 0 inconclusive, 1 not checked.

| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ➖ | cJSON.c | `cJSON_Compare` | unsupported | parameter type not modelled: const struct struct struct struct struct struct struct struct cJSON *const |


[exit 0, wall 14.0s]
```

### cJSON 12c4bf1

```
$ proofline check --base 12c4bf1~1 --head 12c4bf1    # cJSON: 12c4bf1 2024-08-30 Wrong counter increment
## Proofline equivalence check

`12c4bf1~1` → `12c4bf1`: 1 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 0 inconclusive, 1 not checked.

| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ➖ | cJSON.c | `cJSON_Duplicate_rec` | unsupported | parameter type not modelled: const struct struct struct struct struct struct struct struct cJSON * |


[exit 0, wall 8.2s]
```

### cJSON 766dd9d

```
$ proofline check --base 766dd9d~1 --head 766dd9d    # cJSON: 766dd9d 2023-07-01 Fix a null pointer crash in cJSON_ReplaceItemViaPointer (#726)
## Proofline equivalence check

`766dd9d~1` → `766dd9d`: 1 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 0 inconclusive, 1 not checked.

| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ➖ | cJSON.c | `cJSON_ReplaceItemViaPointer` | unsupported | parameter type not modelled: struct struct struct struct struct struct struct struct cJSON *const |


[exit 0, wall 8.8s]
```

### cJSON d321fa9

```
$ proofline check --base d321fa9~1 --head d321fa9    # cJSON: d321fa9 2022-01-19 fix: print int without decimal places (#630)
## Proofline equivalence check

`d321fa9~1` → `d321fa9`: 1 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 0 inconclusive, 1 not checked.

| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ➖ | cJSON.c | `print_number` | unsupported | parameter type not modelled: const struct struct struct struct struct struct struct struct cJSON *const |


[exit 0, wall 6.8s]
```

### cJSON a78d975

```
$ proofline check --base a78d975~1 --head a78d975    # cJSON: a78d975 2024-08-25 cJSON_DetachItemViaPointer: added test and fix for check for null in item->prev
## Proofline equivalence check

`a78d975~1` → `a78d975`: 19 changed function(s): **8 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 4 inconclusive, 7 not checked.

| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ➖ | cJSON.c | `cJSON_DetachItemViaPointer` | unsupported | parameter type not modelled: struct struct struct struct struct struct struct struct cJSON * |
| ✅ | tests/misc_tests.c | `cjson_add_item_to_object_or_array_should_not_add_itself` | proven |  |
| ✅ | tests/misc_tests.c | `cjson_add_item_to_object_should_not_use_after_free_when_string_is_aliased` | proven |  |
| ➖ | tests/misc_tests.c | `cjson_create_array_reference_should_create_an_array_reference` | unsupported | calls functions without a body: UnityAssertEqualNumber |
| ➖ | tests/misc_tests.c | `cjson_create_object_reference_should_create_an_object_reference` | unsupported | calls functions without a body: UnityAssertEqualNumber |
| ❔ | tests/misc_tests.c | `cjson_create_string_reference_should_create_a_string_reference` | inconclusive | internal error: invalid literal for int() with base 0: '"I am a string!"' |
| ❔ | tests/misc_tests.c | `cjson_delete_item_from_array_should_not_broken_list_structure` | inconclusive | cbmc: Out of memory |
| ➖ | tests/misc_tests.c | `cjson_detach_item_via_pointer_should_return_null_if_item_prev_is_null` | skipped | function added |
| ✅ | tests/misc_tests.c | `cjson_functions_should_not_crash_with_null_pointers` | proven |  |
| ➖ | tests/misc_tests.c | `cjson_get_number_value_should_get_a_number` | unsupported | calls functions without a body: UnityAssertDoubleSpecial, UnityAssertDoublesWithin |
| ✅ | tests/misc_tests.c | `cjson_get_string_value_should_get_a_string` | proven |  |
| ➖ | tests/misc_tests.c | `cjson_replace_item_in_object_should_preserve_name` | unsupported | calls functions without a body: UnityAssertEqualString |
| ✅ | tests/misc_tests.c | `cjson_replace_item_via_pointer_should_replace_items` | proven |  |
| ✅ | tests/misc_tests.c | `cjson_set_bool_value_must_not_break_objects` | proven |  |
| ❔ | tests/misc_tests.c | `cjson_set_valuestring_to_object_should_not_leak_memory` | inconclusive | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (loops need more than 8 unwindings) |
| ✅ | tests/misc_tests.c | `ensure_should_fail_on_failed_realloc` | proven |  |
| ❔ | tests/misc_tests.c | `main` | inconclusive | counterexample input crashes the original natively (undefined behaviour, e.g. NULL or out-of-bounds access, or a CBMC/native semantics gap) |
| ✅ | tests/misc_tests.c | `skip_utf8_bom_should_not_skip_bom_if_not_at_beginning` | proven |  |
| ➖ | tests/misc_tests.c | `skip_utf8_bom_should_skip_bom` | unsupported | calls functions without a body: UnityAssertEqualNumber |


[exit 0, wall 202.9s]
```

### jsmn 824d9a7

```
$ proofline check --base 824d9a7~1 --head 824d9a7    # jsmn: 824d9a7 2015-10-17 applied fix from wireshark
## Proofline equivalence check

`824d9a7~1` → `824d9a7`: 1 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 0 inconclusive, 1 not checked.

| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ➖ | jsmn.c | `jsmn_parse` | unsupported | parameter type not modelled: jsmntok_t * |


[exit 0, wall 5.8s]
```

### jsmn 86350f2

```
$ proofline check --base 86350f2~1 --head 86350f2    # jsmn: 86350f2 2014-02-09 a proper fix for signed comparison
## Proofline equivalence check

`86350f2~1` → `86350f2`: 1 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 0 inconclusive, 1 not checked.

| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ➖ | jsmn.c | `jsmn_alloc_token` | unsupported | parameter type not modelled: jsmntok_t * |


[exit 0, wall 4.8s]
```

### jsmn edd7518

```
$ proofline check --base edd7518~1 --head edd7518    # jsmn: edd7518 2015-10-17 fixed return value on incremental parting
## Proofline equivalence check

`edd7518~1` → `edd7518`: 1 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 0 inconclusive, 1 not checked.

| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ➖ | jsmn.c | `jsmn_parse` | unsupported | parameter type not modelled: jsmntok_t * |


[exit 0, wall 4.4s]
```

### jsmn 4ce4404

```
$ proofline check --base 4ce4404~1 --head 4ce4404    # jsmn: 4ce4404 2016-10-01 Seems to actually fix zserge/jsmn#81
## Proofline equivalence check

`4ce4404~1` → `4ce4404`: 0 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 0 inconclusive, 0 not checked.

No changed C function definitions.


[exit 0, wall 1.6s]
```

### inih cd5f939

```
$ proofline check --base cd5f939~1 --head cd5f939    # inih: cd5f939 2024-10-20 swap rstrip and lskip to reduce execution time of strlen() (#177)
## Proofline equivalence check

`cd5f939~1` → `cd5f939`: 1 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 0 inconclusive, 1 not checked.

| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ➖ | ini.c | `ini_parse_stream` | unsupported | parameter type not modelled: char *(*)(char *, int, void *) |


[exit 0, wall 5.5s]
```

### inih 0a87bf1

```
$ proofline check --base 0a87bf1~1 --head 0a87bf1    # inih: 0a87bf1 2019-10-08 Fix possible int overflow in reader cb (#88)
## Proofline equivalence check

`0a87bf1~1` → `0a87bf1`: 1 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 0 inconclusive, 1 not checked.

| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ➖ | ini.c | `ini_parse_stream` | unsupported | parameter type not modelled: char *(*)(char *, int, void *) |


[exit 0, wall 4.9s]
```

### inih 7947172

```
$ proofline check --base 7947172~1 --head 7947172    # inih: 7947172 2026-12-07 Skip truncated line when INI_STOP_ON_FIRST_ERROR is set (#233)
## Proofline equivalence check

`7947172~1` → `7947172`: 0 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **0 behaviour change(s) confirmed by native execution**, 0 inconclusive, 0 not checked.

No changed C function definitions.


[exit 0, wall 2.9s]
```

