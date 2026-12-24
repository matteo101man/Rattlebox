# rb_random: Bevy parity

`done` means a test exercises it.

| Bevy feature | status | where | note |
|---|---|---|---|
| Seedable generator | done | `lib.rt` | SplitMix64; not cryptographic; not bevy_rand |
| Sampling ranges, weights, shuffle | done | `lib.rt` | integers proved in range |
| Shape sampling | partial | `lib.rt` | circle and sphere directions, box; no interiors of other primitives |
