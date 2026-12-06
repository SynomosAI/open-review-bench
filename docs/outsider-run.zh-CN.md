# 十分钟自己跑一遍，把输出留下来

这页存在，是因为这个仓库现在每一个数都是我们自己量的：29 行竞品表的 `verified_by` 一栏，至今全部写着 `us`。
我们量出来的东西，写得再好也不会自己变成别人做的检查。所以这页能做的只有两件事：让你的跑一遍足够便宜，
让跑出来的东西能被记下来。

到这一刻为止，这页产出的**外部回执是 0 份**。`TRIAL.md` 里记的那一次端到端走通（day 60）是维护者自己开的 issue，
凡出现处都标明了这一点。

## 三步

你只需要 `git`、Python 3.11 或更新，别的都不用。不用账号、不用密钥、不用装东西。

1. **拿树。**

   ```
   git clone --depth 1 https://github.com/SynomosAI/open-review-bench.git
   cd open-review-bench
   ```

2. **把你的那句话交给它。** 写你想让人看的那一件事，不必是关于我们的。

   ```
   python probe.py --text "the stage_evidence field is never checked for a pacemaker case" --out out/x
   ```

   预期：第一行打印的是 `known-gap`、`known-subject`、`unknown`、`unknown-empty` 之一，`out/x/reply.md`
   里是你在 issue 上会收到的那条评论。回复末尾应当有一行说明你这句话**没有带来**什么（证据行、反向对照）——
   不管你带没带，那行都在。

3. **跑守卫。** 这些是页面上那些主张背后的检查。

   ```
   python docs/number_check.py --check
   python docs/number_check.py --sweep
   python gap-cards/gap_cards.py --selftest
   python probe.py --selftest
   ```

   预期：`--check` 打印 `23 retyped facts agree with the scripts that own them`；`--sweep` 打印它找到的
   卡数陈述条数与空的 `problems`；两个自测都已 `"ok": true` 结尾。

## 什么算回执

在 issue 里贴回来：**准确的命令**、**退出码**、**你看到的输出**——包括失败的那部分。
复现了数字的，是数字的回执；对不上的更值钱，因为那是唯一能把某一行从 `us` 挪开的证据。

我们不会做的：改你的贴文、把它概括成一个 PASS、或者把它当成背书引用。你的贴文会连你的账号一起，
记在它触及的那行旁边；不这样，就不进记录。

## 这页解决不了的

- 在这里跑绿，只说明检查能复现，不说明它们检查的东西是对的。
- 它不会自己把任何一行变成 `verified`：那要人来签名，而我们签不了你的名。
- 匹配器是一张表。到 2026-12-06 为止，23 张卡里有三张只有打出我们写法的字段名才够得着；为它们试的六句大白话
  当时全部落到 `HUMAN`，于是补齐了这些说法，现在这六句都能落回原位。见 `TRY.md` 与 `python probe.py --vocab`。
