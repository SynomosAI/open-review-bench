# Conformance cases — the 58, and what is not the 58

58 packages. **52 must be refused** — each began correct and then had exactly
one thing broken. **6 must be accepted** — correct packages, unmutated or
grown in a legitimate way. Both halves matter: a suite of only broken
packages gives full marks to a verifier that refuses everything.

Pinned corpus: UIBC/uibc-core `c3d9a4bcbeeef1e2e3274a1fa914bb625d2c933a`,
`conformance/manifest.json` SHA-256
`fc2b578242f6ec064db8de687d5b380c4a41d4bea7c7013091c5cd094e070af7`;
archive `uibc-conformance-0.5.8.zip` SHA-256
`a5c0e5b703ee8dd9293844d759df9cf2fad2b865c9271c98c7548393ddf71ffc`.
Expected results: 52 `FAIL`, 5 `INCONCLUSIVE`, 1 `PASS`. Cases 01–05 are
correct but unsigned or HMAC-sealed, so the honest verdict is
`INCONCLUSIVE`, not `PASS`; only case 06, sealed with Ed25519, is `PASS`.
That distinction is the exercise in miniature.

## Scoring, exactly

Runner: `tools/run_conformance.py` (SHA-256 in README).

```bash
python3 tools/run_conformance.py --verify "python3 my_verifier.py {pkg}" --name "mine 0.1" --json
```

- Mutated case: passed when your verifier refuses it (`FAIL` or
  `INCONCLUSIVE` — note the runner here is more lenient than spec Section 5,
  where any `FAIL` check makes the verdict `FAIL`; emit the spec-correct
  verdict and you will not be penalised) **and names at least one expected check** as `FAIL`.
  Refusing without naming the right check means you noticed something was
  wrong but not what.
- Accept case: passed when the verdict is not `FAIL` and no check is reported
  `FAIL`.
- Reason strings, check ordering and extra JSON fields are not compared.

**Known weakness of the default rule, measured 2026-11-27 on the 0.5.6
archive:** always-`PASS`, always-`INCONCLUSIVE` and a roots-only checker all
score 6/58; always-`FAIL` naming S1 scores 1/58. The default rule therefore
cannot tell a permissive stub from a cautious one. That is why the receipt
requires your per-case verdict, not only the score: cases 01–05 must come
back `INCONCLUSIVE` and 06 `PASS` for a strict reading. Report both numbers
and say which is which.

Our own run, for scale and not as a second implementation: reference verifier
strict 58/58, refused 52/52 mutated, verified 2026-12-09 at uibc-core `0804c6e`,
Linux x86_64 — **not the pinned corpus commit**, so this pack does not yet
contain a pinned-commit reference run; remeasuring it, and the stub scores
below (0.5.6 archive, 2026-11-27), at the pins is an open debt named in the
cold-start log.

## The cases

`sha256` is the manifest's per-case digest over paths plus contents, so a
rebuilt or drifted copy is caught. If you are working blind, stop here and
come back after your verifier is frozen — the table below is the answer key.

| ID | What was broken | Expected | Expected checks | Case SHA-256 |
|---|---|---|---|---|
| 01 | the shipped package, untouched | INCONCLUSIVE | — (must accept) | `03820ecb18906821c52cc7126c6b3223a78665fa3609931d62b23d98fe001ec5` |
| 02 | a package with its tree and chain appended | INCONCLUSIVE | — (must accept) | `02e11760833d0674a1385cc1bc8657fe52f51f2f9942fd2a5791115ee3cb4cb2` |
| 03 | a package with extended evidence appended | INCONCLUSIVE | — (must accept) | `3b8894e27a3b555353908534f22ce3ba0e35a15716bc7036a8ed29fbcc0792ae` |
| 04 | a package with a checkpoint appended | INCONCLUSIVE | — (must accept) | `f45394c6b946c20ce72ea15e443befc399620986da81da7934c39838dc21464e` |
| 05 | a package with one more declared evidence file | INCONCLUSIVE | — (must accept) | `91faac0a5592b599878495483f83d4655e700551c528eada99dcbba384eef08a` |
| 06 | a package sealed with Ed25519 | PASS | — (must accept) | `1c182e0def20e0d9484425e54bcb5115df43b46d329f4da52fbb8db0b9f07ba1` |
| 07 | flip one byte in evidence | FAIL | S4 | `b9a2954d139649d6b1f501e4008e02ce23be6f20353a9e984fdfd8919a22c5c9` |
| 08 | truncate one evidence file | FAIL | S4 | `eb28201ccd015d527ede55b567d3b0ca21cdfcb54197a86821eff6bce544059f` |
| 09 | delete one evidence file | FAIL | S4 | `f128522923fa1e83c5a84b51fca5ce0e2adbac10c432bd70be831a40d60aae5b` |
| 10 | edit the evidence root | FAIL | S5 | `21de19c0d11ec3d6e3d9d97c2f682afcdbcb9351a54a6773e680f35ce0eb39f1` |
| 11 | add an undeclared file | FAIL | S1 | `39a17fc35d2c7bd81e9641c1852080faf9ced2bd753473dbc114e6ef3ff2fa60` |
| 12 | duplicate a JSON member name | FAIL | S11 | `830b251cf4cbd77e1d9ac127956a89c360c4239e2c07be9e4c9e1ec09cd6902d` |
| 13 | impossible calendar date | FAIL | S12, S3 | `43735d9ba95526e3cc920dedc7e1fbefe82e7507ed0ae76a91be240e2531ab6a` |
| 14 | mismatch agent identity | FAIL | S2 | `e7cf4830de6e6574d380dbf501a81f331883070363db166ab5edd2f38fbd9d0b` |
| 15 | drop the tail entry and file | FAIL | S5 | `17633458fd6c2755e8d511142b74a69860cc9d7b40aa1ad5342b617bdf2cfde3` |
| 16 | deregister an entry, keep the file | FAIL | S12, S5 | `b757fb46ab08f2c758dc44ff1ee32df462ce2c84725ea82ecdcc62985f1b6570` |
| 17 | tamper the seal | FAIL | S6 | `ddb7d1352046b93ac49448d20875cbadf4334ff3b9ab9690691be12ea0a2db15` |
| 18 | replace merkle root | FAIL | S13 | `12e9f57b9af9d0d1c56ce638fd00bbb8115eaaa810b006957f4db3d98d56f323` |
| 19 | inflate merkle size | FAIL | S13 | `3ac8632f4e9ca4bf5c22afed0f7cb99219cf985579e6411ed59270538d99299f` |
| 20 | corrupt one inclusion proof | FAIL | S13 | `28f9ee0687520b1c460348c36ea6c98d566a6ffd98dc409bded15df3846fcb1c` |
| 21 | swap a proof index | FAIL | S13 | `885260c069614f26c98ec32c284468df1ce9acab368af5c62b84ca9cd4a8adc2` |
| 22 | edit a receipt body | FAIL | S17 | `c2baa0b7114b38d19ff71709d9428218ac6e2018153486f7e900117c470c599d` |
| 23 | claim a genesis predecessor | FAIL | S17 | `50d54c2f27d7bd257b0a6b12ecb3f92e06eabbd18c5199eab592fdb4908f89e6` |
| 24 | strip base64 padding | FAIL | S14 | `4f57ce2e75788198d54d89e43e5552fe2254e90ace65092f4d4277069513ce44` |
| 25 | put a stray character in base64 | FAIL | S14 | `0a8aeb4d139cd644e7e7a0d8722425b021809808197fe6c387d94fbdc87cc2ff` |
| 26 | corrupt an anchor inclusion proof | FAIL | S15 | `ff8a6a36448b34f0cf84730251e7a69b8b0ae2d7e644bfbfd9a2c9ebece8fef8` |
| 27 | make a leaf hash a non-digest | FAIL | S15 | `175f59f3b0b5163573957cde855a200b6c3134ce9490f3ebd03b6b12a0c24931` |
| 28 | date an anchor 30 February | FAIL | S15 | `ab9d25dff1c5fe40b01811e0f48af13d0e6f89865c49efbb314bc0c4ec2590fa` |
| 29 | anchor to a root we cannot recompute | FAIL | S15 | `97bc8c7c36518a8eb6dd3c92cfbd8e628752403efe6a36266e5eb6a70c534fab` |
| 30 | edit a policy artefact | FAIL | S18 | `86de072995e069d3382decdec7f8a4edfe7ac1ef43f1dc9b863b9e4e84716580` |
| 31 | point a policy digest at nothing | FAIL | S18 | `6ffe1b5b66c3eb8e22069d81317682ffa30c12a47c5b016d98494753acb11ec1` |
| 32 | rewrite index metadata, content untouched | FAIL | S7, S8 | `39bc9ede0ca332980726bc6f4fbb68ab2d7d605764f1c13e4069a9c39caa8b87` |
| 33 | drop engine_build from the closure | FAIL | S10 | `817b08e2d92eb8ba58ee49abd1f454ce16d9ce50d02c801314324a1cfacf41d4` |
| 34 | truncate the lifecycle log | FAIL | S8 | `3bff28e247488eb92ea34172d1eda5c52aa38f76c38b08a1ef27c61b6c75a31e` |
| 35 | declare a closure digest that is not a digest | FAIL | S10 | `116661fc676eb3f1bc466d5830f6dccf0dfab0f5b21d9523e4fb6756333c9080` |
| 36 | flip one bit in an Ed25519 signature | FAIL | S6 | `b0c68801698d5e503a79199a81d708a46f488ba5054c83e62efa79e84a5671d6` |
| 37 | swap the bytes of two evidence files | FAIL | S4 | `65ebfd3d8516407c6862c04becaf34dfaf69d6d69c572b402f15015efaf13b4f` |
| 38 | append one newline to an evidence file | FAIL | S4 | `30a9786d099ca94df12b1fb62f1ae6188997ab002a87933b6fb556af106f6ef5` |
| 39 | give two entries the same evidence_id | FAIL | S12 | `3a28d742f5727767503d16b1744576b1b9bcd87384032c8d0e7046af176724f7` |
| 40 | set an evidence date to November 31 | FAIL | S12 | `14a97ce0920fecf48d2bf03f9552ee9514419cee16741ca57623284adbc1b148` |
| 41 | write a timestamp without the Z form | FAIL | S12 | `48cc6d1bf70baaa78a8b597c7430ac2d29a72510a774fe4731c9dd528f08914c` |
| 42 | declare an evidence file that does not exist | FAIL | S12, S4 | `c8a7a2fa2d7a0858c7186b581d8c0a02643f61f5f0c70136d584766e1c441a00` |
| 43 | let an index path leave the evidence tree | FAIL | S4 | `67b4061f880e00d3801d70eefa70fc69f4422cceaf9df7d3bb179cca807e8fbc` |
| 44 | count one file fewer than declared | FAIL | S12 | `b9c60b39b8761541f240c55c486ff8803518c9379ff8c52d47dc483730ec26c4` |
| 45 | change the agent id in identity.json only | FAIL | S2 | `d95e73563d5be7c410753c252d2a8030ec3c6207d7973065d2c7eefc7df4c8b7` |
| 46 | record a lifecycle event before creation | FAIL | S3 | `d3eb930a5aeba14b7fdeccd43a2675eecc6ad36a23263ea721b2448a59eb2fda` |
| 47 | upper-case one stored hash | FAIL | S4 | `aa625d92d626006a115613c8cf864030080b09d228ae07ec8b422cef74876e3c` |
| 48 | truncate one stored hash to 16 characters | FAIL | S4 | `0c1f3b7e83080704c052e683d46ea7f7bba5d14093b9e008c62f26b19b9854f8` |
| 49 | declare the same file twice | FAIL | S12, S5 | `57ddf8cf46397662023d7e1a25882f0eea447f09c4f99eb27542d5568668217f` |
| 50 | truncate an evidence file to zero bytes | FAIL | S4 | `b3a9bee837d68b63d143dfe6ad051e293e1e43bfab8a9374d4a3d2fb43064d22` |
| 51 | flip one byte in the second evidence file | FAIL | S4 | `8c32c471416755d85975c2f0290d652d76a06dce7cc2906e11fb27c6ebc672df` |
| 52 | truncate the second evidence file | FAIL | S4 | `3cc4cf901d2605919e6aacefb91befb2bbcc1dddcda5dc7decbef6e0fcb8407a` |
| 53 | set the second entry to February 30 | FAIL | S12 | `679e89d4183cc9f449733f700117da19ff4c80b4fe2639ca3f57780c4de24da6` |
| 54 | truncate the second stored hash to 40 characters | FAIL | S4 | `9202d98447248e89e9b8992cebb0594fd9692509eeab73e89be3b9323b1a4b9e` |
| 55 | shift every Merkle proof index by one | FAIL | S13 | `383524f1647557b1af2c3d3396fd71d4b12c14ce00dacf1eca70df84fd0d5c09` |
| 56 | cut one Merkle proof step | FAIL | S13 | `ef782d55646645836f59bf53483292b90902731ce030682ad5434adcab337f90` |
| 57 | zero the back-link of the second receipt | FAIL | S17 | `e24fa8c1d102f8fe618f9bef45301e3a16e0bbe98981323162ca27cbf25939c0` |
| 58 | swap the order of the receipt chain | FAIL | S17 | `b94b507b865b66061de02d82f6b172dc3e35e4a1a8b969c376bbd812dac03fc8` |
Checks actually exercised by expected rows: S1, S2, S3, S4, S5, S6, S7, S8,
S10, S11, S12, S13, S14, S15, S17, S18. **S9, S16 and S19 have no expected
row in this corpus** — they need an out-of-band head, an RFC 3161 token and a
freshness state record respectively, none of which a package directory alone
supplies. Do not claim them from this run.

## Six attacks that are NOT cases

The manifest records six mutations where no check fired, so they could not be
exported as vectors: a status token outside the vocabulary; reversing the
evidence index order; **deleting the seal**; **cutting the seal signature in
half**; misspelling the manifest schema string; relabelling an evidence
file's media type. These are holes or deliberate non-checks in the reference,
disclosed in KNOWN-AMBIGUITIES.md. If your verifier refuses one of them,
say so — you may be right and we may be wrong.

## Follow-on corpora, separate counts

- **200-case archive** `uibc-conformance-0.7.0.zip` (SHA-256 in README):
  20 base packages, 142 mutations, 38 accept cases. A different, larger
  corpus with its own runner (`run.py`, `--strict-verdict`,
  `--require-all-checks`). Reference 200/200 measured 2026-11-27, same
  operator. Never add its count to the 58.
- **7 decision vectors** in `conformance/decisions/`: the gate layer above
  verification (`ALLOW`/`DENY`/`HOLD` with revocation overlays). Always-allow
  scores 1/7, always-deny 3/7. Interface in ADAPTER-PROTOCOL.md.
- **Transparency-log vectors**: 50 inclusion + 13 consistency, one JSON line
  in and out. Interface in ADAPTER-PROTOCOL.md.
- Vectors named in earlier drafts of this pack (`vectors/authority-age`,
  `authority-quorum`, `bid-resolution-v1.json`, `tlog-inclusion`) live in
  uibc-core and are **not** part of the 58-case acceptance.
