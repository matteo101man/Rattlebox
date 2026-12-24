# rb_reflect

| Bevy feature | status | where | note |
|---|---|---|---|
| Reflect structs and enums | partial | src/macros.rt | a macro lists the fields; structs, unit variants and variants with named fields; no tuple structs, generics, lists or maps; test a_value_round_trips_through_text |
| Get and set by path | partial | src/lib.rt | scalar leaves; a variant change needs all its fields; test a_path_changes_one_field |
| Type registry | partial | src/macros.rt | a closed list written by `registry!`; no run-time registration; test variants_and_the_registry |
| Text serialization | done | src/text.rt | `path=literal` words; tests a_value_round_trips_through_text, junk_is_refused_not_fatal |
| Type information and attributes | missing | | |
| Reflected traits and functions | missing | | |
