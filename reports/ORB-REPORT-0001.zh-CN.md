# 验收报告 ORB-REPORT-0001（中文版）

这一页是同一份报告 JSON 的中文排版，不是译文：站号、结果、计数、提交号和证据等级都
从 `reports/ORB-REPORT-0001.json` 里原样抄下来，只有标签和固定句子是中文。

**两页不一致时，以 JSON 为准，这一页算错。**

## 结论

- 项目：`SynomosAI/open-review-bench`
- 提交：`4f12f5eaa2476ec4c8061740f2d79cfbc1806f60`
- 站数：73
- 通过：73
- 未通过：0
- 证据等级：E2
- 报告时间：2026-12-12T17:29:44+0000

## 逐站

| 站号 | 结果 | 输出摘要 |
| --- | --- | --- |
| `environment` | 通过 | `sha256:cef76b414bd3dbaaa82b6c034582f2d3d9bc26d944c7200dd9a63c62f2077daf` |
| `probe self-test` | 通过 | `sha256:ea060e9c57fca914c8e12792f48cf0a22a02af0a4438756b269e749891ea4b90` |
| `probe four shapes` | 通过 | `sha256:2e4a3515d52d4f48ff7be35fc464c4413d55f40be268d37ebfd026e21f96d52d` |
| `seats self-test` | 通过 | `sha256:f2f337b0593935ca8b6a7be568ea6182c8e3d5f03547ed8f71c4b5b36cf3ba64` |
| `seats table build` | 通过 | `sha256:90ac4c7ea3596fa7ccd5f33f29d49eba99410356ffaaabde672977551c299297` |
| `gap cards` | 通过 | `sha256:51e4a91e45d20e9fae11d7979aad627dbb1e5325c467c89562bfaee09f6780be` |
| `dossier rebuild + tamper refusal` | 通过 | `sha256:24e2bd555cf73539b4ed2254467e9166b7b6b990f6ecea1fc1727dff86aa11c8` |
| `signing self-test` | 通过 | `sha256:881d0af76fce674c726446214ee393eba735315039bb6772c17b7be0f71268ba` |
| `records chain` | 通过 | `sha256:7cf1846f9196bac5f0ac6d24cb0bbe3b54a3f1aa5baa6aac41d54b3e6ea25a07` |
| `uc30 fixtures` | 通过 | `sha256:8443e3a7bbeae6dc230203a8987a764a7cbd5d27d5bb534fa7250a677fa9893d` |
| `expectation basis` | 通过 | `sha256:8f69dad95bf85c045c323f180307b753ea80d4fc9b981c1e721ef99578af4f3d` |
| `reason reach` | 通过 | `sha256:8aa254420911409859556dfe8d54240dcef360857ea26ab111ba2172c846303f` |
| `what would make it a pass` | 通过 | `sha256:15ac5c85477ccb96ddde2b589e6e051bdf9feba3450782f7a9f99d3af01699c3` |
| `garbage is refused, not thrown` | 通过 | `sha256:054d82209d940958f20226a12cba43d025cf97fc61424d07d5df93064f75965d` |
| `packet provenance` | 通过 | `sha256:67b44930e408c4b0e846caa8a80b65b692b7cfbf8bf7874cd5803adb82f4c721` |
| `lifecycle increment` | 通过 | `sha256:a52a9f0d26f0ef14f36df7d931093e6108f1fe8208702cbb372ded03e4f04fe1` |
| `lifecycle field mutation` | 通过 | `sha256:60b4c009dc12c0e3033514824d1ce59f9888970ae40d328cd5a4a18751cae1d5` |
| `plan import` | 通过 | `sha256:21c53a5aba0a7f79f3f0043742ae68885c09121e47f094794361e86ca0563ab1` |
| `card twins` | 通过 | `sha256:51f02359786d0c168a634cbb1f2bc4b511a1818aac6de95564447ff61b88953b` |
| `interop table` | 通过 | `sha256:20c2b4d01248488598341e50e801c49e2c94aa8cdbb46064c0ccbf0177128bf1` |
| `outside worksheet` | 通过 | `sha256:a8d275325b3da581421f064bb140b4315f681ddfe441258d9b8366de565d33f9` |
| `filing channel` | 通过 | `sha256:b046bf0655c2a45bf80f44d416abcdca961f57ebccc05d007897db5b0e4da41f` |
| `outreach drafts` | 通过 | `sha256:c0ab9ace06296f23f1c7efe243e2c47c344acff3d059bb9b05d438d41dbb3d02` |
| `roles and permissions` | 通过 | `sha256:58ec7d5a21989986134aab507efb3eb4fd211d6b49a5acfacbae10f1fc39b0a9` |
| `format lock and schemas` | 通过 | `sha256:dfcaadaebdb547089f1af4db18c5ec3b8b8caf622809936ae52322e4d1fc5ff5` |
| `tamper and delete drills` | 通过 | `sha256:d7150cc844e311a1dd8f461d1964df8412d3fb404c5bf76fd91b6abe95abeccb` |
| `delegation chains` | 通过 | `sha256:ec70106f27c5b49e9a11830921231d93995539f338ce05563e1b6f0fb83ad87c` |
| `page links` | 通过 | `sha256:d5e279ee7a8b43ceea86bc38a56f6eb82d686c5e1652624ec24461549bef9c4d` |
| `every python file parses` | 通过 | `sha256:ad0d0b6491aebb9867834814d46f37e542f6fe044ab2f46169a7c17863f28703` |
| `the bench finds its own contradictions` | 通过 | `sha256:361b3d7eed5192e378e12355494740d22a7767131c082bed63ff8b5087497172` |
| `evidence survives an edit` | 通过 | `sha256:0bf50f4b546a226c0b7794d4ced28fb8b1696ba49b4665eedbd7303b901e538f` |
| `report keeps the results apart` | 通过 | `sha256:0baf08de363295dc0c730734f62e9fbd537eee1f561542fcc47072206a0fb082` |
| `a report can be corrected without erasing it` | 通过 | `sha256:a52a9f0d26f0ef14f36df7d931093e6108f1fe8208702cbb372ded03e4f04fe1` |
| `audit describes the run` | 通过 | `sha256:2c29696b701bdac52356c8ccfe26190f1262f20c4336ad54db8037728a333056` |
| `two machines agree, or someone says why` | 通过 | `sha256:a4c0bc62ba29de57e51e9d527d4fdea4a664d8aa62ed71c02ce970495c58b765` |
| `failing is not the same as not being able to test` | 通过 | `sha256:6668acacab850a577490c769bd7303725f082e0f13b4e17f51ce1d7f5e72a867` |
| `the capability list is not larger than the evidence` | 通过 | `sha256:508495f844b50b1dd4b9a4c844759fbd8b5aaac14c2a71b1b590e1f71155de3f` |
| `a part may not grow without saying what it costs` | 通过 | `sha256:0264b8087656b206f0a9ec76d8296ccbb0bb6d4860087cfcd3d83127e83e8c70` |
| `an asset may not move without a signature` | 通过 | `sha256:9a065222571acdf04614b8311910317cd258884a144093d351e435cc93b6d72b` |
| `a requirement may not be called done without evidence` | 通过 | `sha256:3e761d5e88280048311a0d54f92696396af28787a84e4f629ad27f1dd52b528a` |
| `a report that cannot be checked without us is not a credential` | 通过 | `sha256:6f3e1fd53d5e7b785331ea45fb8e5fcadafd4d8f94e97040169f462db3323da5` |
| `a rule may not change without a version and a reason` | 通过 | `sha256:856314a03051987f98c962db031e829c5a790e9d5694784b6e91c837f13554ca` |
| `a dependency that is not named is a dependency nobody checked` | 通过 | `sha256:2afee6e3fdeccb2f6ce9e915911277ef21859bb3d69e2e85075feb3e5abeedb7` |
| `an exit that only its author can rehearse is not an exit` | 通过 | `sha256:870b79784e93a57de4b03ef2f3349c6c1e55834a8f5ed470aaefa7625b84aed2` |
| `a shared format is not a shared verdict` | 通过 | `sha256:5e9b2a7b1eeb987118040b30eb01f497e85dcc7af343f281ccb569dee6e805f7` |
| `a green run is not a valid test` | 通过 | `sha256:73493190a586ebefa54b421132a03e53f626a75e24c61ac561e03668f68752f9` |
| `an agent may not author its own legality` | 通过 | `sha256:94d32cf27d4dd6a4b82fb499a10ae01d2e19d78374b46710e4ac38ac09f9a5e3` |
| `attention is not adoption` | 通过 | `sha256:bd2700016c91d7e900e554b1078b27476a297778c965ca454b38545869738fb1` |
| `a claim of being better must run` | 通过 | `sha256:1d885b62b674d19cbb1875c087b1870a43f1b621ae60b3b8ffb4445d58de4518` |
| `a module is where its record says` | 通过 | `sha256:46193f354f7297d43e785c733907b7959ddf9db476c2c64f32bbceaf0b338bd6` |
| `a report must name the commit it ran on` | 通过 | `sha256:f6828d76508432822ecc0f64d2b0662f1dd1095d7d3ca554917dff83ff6f9099` |
| `the evidence a run stands on is one hashable list` | 通过 | `sha256:d789e71e041c5472af8fdf06279bc66ccf5f035f5feaa5017396d2beafae0cd7` |
| `a report does not become reviewed by being written` | 通过 | `sha256:7424f2522c7d16f7abf12bd9430ba94dfe11cf2b6ea87fc6b4302d8a7f8b87cc` |
| `a claim is only as strong as the receipt it names` | 通过 | `sha256:1b8b137abe865516315a1abe705f222dc5ddb1cf0b6457818f477d94395e4b16` |
| `a deletion is a record, not an absence` | 通过 | `sha256:df55ad0197bf80a6b13555539f5c1ecd9c22898a67daf87f07491af5b6af954b` |
| `a period nobody checks is a sentence` | 通过 | `sha256:a05b9a846de4e654d57ee64890227b4da4cdd7b831a2c4617d67486b57cc9451` |
| `a local rule may tighten the core, never loosen it` | 通过 | `sha256:053d9b0cd6c431ef741ce840f691dc1df18427aa13cc7c96b1046001dc46c8cc` |
| `a redaction is a record, not an absence` | 通过 | `sha256:8d040fdbd452102ae300e9eec4f02052ca49eeb1b6730ecc91342390296e3d38` |
| `a mapping says which clause, never that we comply` | 通过 | `sha256:8598883afafc5af89be37057ecd77f0f0465860146f4d18d0ee5163eaf714a18` |
| `a dispute keeps the bytes and the rule that judged them` | 通过 | `sha256:de28f2918c07f80a43a3a6d83fbc1c65ddb0a3e417ab08c291de0165a67e5b9f` |
| `a verifier is a person, and not the author` | 通过 | `sha256:f3eae2a78975b4446099bd0a4382a18d37a5484e6b646c0243ca9fdc2fab16c4` |
| `a plain note becomes a dispute, and the rules do not move` | 通过 | `sha256:70687575bec3bfb6bccdca20964682cd63bba272072b00f23478b13c6d841616` |
| `the report body speaks a second language and carries the same facts` | 通过 | `sha256:a2f94f61bd56000d4db260c94a09693fc3caa7099e626f9ede47670c404b871e` |
| `a report names who issued it, and says nobody checked that` | 通过 | `sha256:34f8d94dce62fdf670a80ca6213a9ebe7d6082d1a54fd3e70afa2be86e95ba39` |
| `a dataset somebody else can load, and a card that says what it cannot prove` | 通过 | `sha256:684068aab063828dc3963f934b0ac44d59ac05d0cd5e4e8b2e1fea76a59f5990` |
| `a claim of two institutions needs two of them` | 通过 | `sha256:7841eb7f0602ac6739f1a6a8a48c55afd42942315bf25c97cd540aa05d33955d` |
| `nothing crosses a border unless somebody wrote it down` | 通过 | `sha256:18375b9d8415e32641bb3682360eb6fcb493c5f2a202c7063874cbb4cfceff40` |
| `a citation is a claim with a time on it` | 通过 | `sha256:93b82dd5f3351b6ae322f983ccd2c4cf8e7f5d506fe29bcabb5c8dba8486b03d` |
| `a timestamp nobody walked is a claim about cryptography` | 通过 | `sha256:e8ce603de41d6cd006c6f8bccf96e3442533043bbbac2023e05485c0365d599b` |
| `one entry can be proved to a stranger who does not hold the ledger` | 通过 | `sha256:98174cc58f53e3059d175ea08eb01f54b56306a970ac4103ae65f81534963d47` |
| `the order the derived files are rendered in is written down, not remembered` | 通过 | `sha256:a38724316b71b83b34bf88795d5d0b1cd33601989aa6503c608b98c219b29a82` |
| `an age can be recomputed, and the count it cannot reach is printed` | 通过 | `sha256:e22b802e52bb516d990a72c52937a84589c5365947b8c13f5288ac4da19ee1d3` |
| `a run's report can be carried into the tree, and a shorter one cannot` | 通过 | `sha256:58b4bdacaa50be15ad3d8776f52e9209fc4cd54c8b7ed6e2fdf95becb8922e7e` |

## 局限

- 英文原文：a maintainer ran this; E3 needs an outside party to repeat it and E4 needs an outside review, and the count of outside records on this bench is 0
- 英文原文：a case result says the station held, not that the check is the right check

局限条目照抄英文原文而不译，是因为一句话的转折被译错时，读起来仍然通顺。

## 证据引用

- `EV-0001` · `a3b30bc26da2a3b53c2375c0ffda12a6417b3b42b00bfa292e55e05e9cff2da3` · held

英文版为 `reports/ORB-REPORT-0001.json`（正文）与 `reports/REPORT.md`（可读版）。
