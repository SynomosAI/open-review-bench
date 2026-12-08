# 什么会离开这台机器，去了哪里

`GLOBAL.md` 隐私表第 10 行原本写着：*尚未 —— 什么都离不开这台机器，所以没有流可配置*。前半句是一个信念，后半句是错的。这个仓库每一轮都把自己的字节推送到另一个国家的主机；它把自己的出版物读回来比对、从包索引装一个依赖、从同门仓库取一个压缩包、去问公开页面今天怎么说、有 issue 来了回一条评论。这些从来没有写在任何能被数出来的地方。

一份什么都不列的登记册，和一份没人维护的登记册，读者分不出来。`crossborder/flows.json` 列出每一条流，`crossborder/crossborder.py` 拿树本身去校验它，而不是拿对树的记忆。

```
python crossborder/crossborder.py --status
8 flow(s) over 12 site(s); 6 cross a border, 1 go to a country nobody here can name,
0 stay domestic, 1 never leave the machine; 2 of them write, and each says where the write is logged
```

## 行是怎么找出来的

不是背政策背出来的。`--scan` 遍历整棵树，报告每一个能触网的站点：导入了 `urllib`、`http.client`、`socket`、`requests` 一类的 Python 文件，或者执行 `git push`、`git clone`、`curl`、`wget`、`pip install`、内联 `urllib` 的 workflow。这个提交上是十一个站点：六个 Python 文件、五个 workflow。

`--check` 拒绝任何被扫出来却没被任何一行认领的站点。一条新的网络调用没法悄悄进来：它一进来就是红的，处理方式只有两种——写进登记册，或者删掉。

## 一行里有什么

每行有 `id`、`what`、`direction`（`read` 或 `write`）、`sites`、`destinations`（主机、国家，是企业就写主体）、`data`、`purpose`、`basis`、`frequency`、`log`、`retention_at_recipient`，以及 `border`。

`border` 不是手写的。登记册给出 `from_country`，检查器按目的地重算每一行：`domestic`、`cross`、`unknown` 或 `loopback`。写下来的和算出来的不一致就拒收，因为那说明这一行没有人算过。

## 检查器拒绝什么

- 能触网、却没有一行认领的文件。那就是一条未申报的流，不管它拿回来的答案用来做什么。
- 没有 `sites` 的行。一句关于空无的话。
- 同一个站点被两行同时认领。一根管子一个主人。
- 指向树里已经不存在的文件的站点。登记册在描述一个不在了的文件。
- 没有 `host`、或没有 `country` 的目的地。
- 国家写 `unknown` 却没有 `note`。不知道是记录；不知道又不说明为什么，是耸肩。
- `basis` 里出现 *comply*、*conform*、*certify*、*satisfy*、*meet* 的行。那是结论，登记册里只放事实。同样五个词在 `compliance/` 里也被禁，理由一样。
- 声明 `read`、站点却能推送或发帖的行。登记册在跟旁边的代码互相打脸。
- 声明 `write`、`log` 却空着的行。没人查得到的写入不算交代过。
- 缺 direction 的行，或缺 `from_country` 的整本登记册。

`--selftest` 15/15：每条拒收一个用例，另加两个必须放行的——国家 `unknown` 但写了理由，以及树里现在这一本。

## 七行，一口气说完

推送这棵树（`write`，到 `github.com`，美国）。用台架自己的判词回一条 issue（`write`，到 `api.github.com`，美国）。把出版物读回来比对字节（`read`，`api.github.com` 与 `codeload.github.com`，美国）。取一条被引条款的原样字节（`read`，`raw.githubusercontent.com`，美国）。去问别家项目的公开页面今天怎么说（`read`，主机在运行时由 `competitors/` 指定，国家 **unknown**，并写明了为什么）。探一个回环地址，那不离机（`loopback`）。CI 跑电池前要下载的东西（`read`，`pypi.org` 与 `github.com`，美国）。

五行跨境，一行进了这里没人说得出国名的地方，一行没有离开这台机器。

## 这份登记册做不到什么

它拦不住一条流。它看不见这棵树不包含的工具发出的请求——你自己开的浏览器、编辑器、手工跑的包管理器。它不知道对方怎么处理自己的日志；一行写的是这棵树送出了什么，不是远端留了什么。它也无法确认所写的国家就是字节实际经过的国家。

它能做的是把问题变成可数的：**十一个站点，七行，零条未申报**，以及一个会在新流上线之前就把它变红的检查器。

## 复现

```
python crossborder/crossborder.py --scan
python crossborder/crossborder.py --status
python crossborder/crossborder.py --check
python crossborder/crossborder.py --selftest
```

英文页：[crossborder.md](crossborder.md)。