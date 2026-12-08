# 派生页面的渲染顺序，只写一次

这个仓里几乎没有什么是人能写而脚本能写的东西。但脚本之间并不独立，而且依赖的方向往往和它们被列出来的顺序相反：

- `publish/manifest.py` 记录每个输出的字节，所以先渲染清单再去渲染那些输出，记录下来的就是马上要变的字节。
- `ip/ip.py` 用 `git ls-files` 数文件，所以它对未提交的文件一律是旧的——只有提交之后才成立，`--freeze-core` 同样作用于一次提交。
- `panorama.py` 数页面和脚本，`zh_cover.py` 数这些页面的中文镜像，`outward_check.py` 数页面与链接，而 `diagnose/diagnose.py` 自己的「页面与脚本一致」检查要读这三个计数。
- `docs/number_check.py` 根本没有写手：它读别人留下的数字，拒收把数字重抄一遍的页面。

连续三轮，这个顺序是装在脑子里的，而且都错了一次。第 21 轮把清单渲染在 `diagnose` 与 `trust` 之前。第 22 轮把 IP 矩阵渲染在文件提交之前，CI 红在 `the matrix on disk is stale`。两次都是一个有顺序的命令就能消掉的差异。

`converge.py` 把这个顺序写死一次，每一步都带上「它为什么在这里」的理由，然后按序执行。

## 计划

十一步，其中十步有写手：

    audit → panorama → zh_cover → outward → diagnose → complexity
          → trust → ip → dataset → number_check（无写手） → manifest

`--plan` 打印同一份清单，每行后面接着理由——理由才是关键：一个没写理由的步骤，是没人敢挪的步骤。`problems()` 直接拒收三种计划：清单不在最后、名字重复、某步没有理由。

`diagnose` 的位置是这个文件第一版里错的地方。它的「页面与脚本一致」读的是 `panorama`、`zh_cover`、`outward` 写出的计数，排在它们前面就会把昨天的计数当成发现，然后写出一份这三步一跑就立刻过期的报告。工具在自己的第一次 `--check` 上就抓到了这一点，改法是挪三步，而不是加一个例外。

## 它拒收什么

- 不以清单结尾的计划：最后一步记录它上面所有东西的字节。
- 同一个名字出现两次。这不是假设——把 `outward` 前移时就发生过，`--run` 拒绝启动，而不是去跑两份中的一份。
- 没有理由的步骤。
- 写手不是写手：渲染形式必须以 `--write`、`--render` 结尾，或者是一个本来就不带标志就写文件的脚本。

而在一次运行中，**第一个失败就停下**。它之后的每一步都打印成 `not run`。一份报告不能从走到一半的计划里拼出来。

## 它故意不做什么

- **不提交、不冻 census、不重冻核心资产。** 这些作用于一次提交，而一条既渲染又提交的命令，中间不留任何一刻让人看见树。`--plan` 把这三件事打印成运行之后的步骤。
- **不判断某个失败可以容忍。** 没有 `--force`。
- **不认识不在清单里的脚本。** 新增一个渲染步骤要在这里手工登记并写明理由；清单本身就是登记表。

## 那一个站

`the order the derived files are rendered in is written down, not remembered` 会跑 `--selftest`、`--plan` 与 `--check`，解析打印出来的计划（十一步、清单在最后、每步都有理由），并在只读那一遍的前后各取一次 `git status --porcelain` 快照。一个会写文件的「只读形式」会被抓成「工作树变了」——这是唯一能发现「只读」只是说法、而不是性质的办法。

它的自检注入一个会失败的步骤和一个没有写手的步骤：运行停下、后面的步骤从不打印、它被报成 not run、没有写手的那步被明说跳过。

## 怎么跑

    python converge.py --plan        # 顺序与理由
    python converge.py --check       # 每步的只读形式，遇到第一个不一致就停
    python converge.py --run         # 每个写手，按序
    python converge.py --selftest

`--run` 之后：提交，然后 `python ip/ip.py --freeze-core`，再单独用一个提交冻结 census。这三件 `converge.py` 都不做，跑完会自己说出来。

> 本文是 `docs/render-order.md` 的中文版。英文页是主版本；两页若有不一致，以英文页为准。机器翻译入口见 `README.md` 的「读中文」一节。