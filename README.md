# Codex 课堂演示：从英文政策摘要到有证据的比较表

学生将回答一个问题：**这些摘要对公共交通工具内吸烟给出了什么规定？** Codex 先读原句作初判，本地脚本复算词频并检查引文是否来自对应国家。教师和学生再核对适用范围。全程可以在已有的 Codex 会话中完成，无需单独申请 API 密钥或安装 Python 包。

## 课堂怎么演

1. 在能运行 Python 3.9 或更高版本的电脑上，把本仓库作为项目文件夹打开。在 Codex 中发送 [第一条消息](PROMPT.md)。它会读取四条原创虚构英文摘要，现场填表并生成实际文件。虚构国家名以 Example 开头，示例网址使用不可访问的 `example.invalid`。
2. 打开 `outputs/session/phrase_frequencies.csv`，请同学找出哪两篇样例都写了禁烟短语，比较各自的分母。再打开 `outputs/session/transport_coding.csv`，沿着 `evidence_en` 检查每一项判断。
3. 投屏追问：“Example Hills 说车站能设吸烟区，可以据此判断公交车内吗？”让学生指出原文中的 **terminals**。再看 Example Coast，逐一比较公交车和渡轮。虚构小样的参考判读在 [对照表](examples/fictional_decisions.csv)，请在学生作答后展示。
4. [上一个课堂项目：AI 辅助采集](https://github.com/asassheng/global-health-policy-collect) 的三个模式都生成兼容 CSV。两份仓库相邻时，可把提示词第一行的文件名换成 `../global-health-policy-collect/outputs/demo/policies.csv` 练习项目间交接。通过 GitHub 的 Download ZIP 解压时，采集项目的目录通常叫 global-health-policy-collect-main，此时使用 `../global-health-policy-collect-main/outputs/demo/policies.csv`。先检查输入里的 source_mode 是否为 demo，再请同学找出能支持判断的原句。需要展示四类编码时，用本仓库自带的虚构练习。
5. 换成真实资料时，将上一个项目通过 live 或 snapshots 生成的专题 CSV 放入本地 `inputs/policies.csv`。把提示词的输入换为这个文件，将其中的输出目录统一换为 `outputs/real-session/` 后再运行。本地 `inputs/`、`outputs/` 均被 Git 忽略。

## 输入与判读

输入采用 UTF-8 CSV，接受带 BOM 的文件，所需列如下。额外字段可以保留。

|字段|用途|
|---|---|
|country|国家或辖区，本次练习每国一个版本|
|topic_text|完整的英文 Smoke Free Places 段落，保留转折、否定和例外|
|url|对应摘要的来源链接|
|updated_date|网页标注的更新日期，采用 YYYY-MM-DD，未标明时留空|
|accessed_date|实际采集日期，采用 YYYY-MM-DD；只有明确标记为 demo 的虚构样本可留空|

可选列 `source_mode` 记录输入来自 demo（虚构样本）、live（在线采集）或 snapshots（快照）。两份输出表保留该标记；旧版五列表格没有标记时输出留空，实际采集日期仍为必填。

脚本将连续英文字母视为一个词，忽略大小写。短语必须连续、保持词序，各词间可有空白；保留 is 等功能词。每千词次数为“本篇短语出现次数 ÷ 本篇全部词数 × 1000”。统计数值仅描述摘要写法。

Codex 自己生成的中间判读表须含 `country,policy_code,evidence_en,scope_note`。最终证据表补回来源网址、两种日期、场所和人工核验状态。原句未谈及公共载客工具时可以填“无法判断”。脚本对国家覆盖、引文原样匹配、类别取值和解释是否填写作检查；证据能否支持判断仍需阅读。课堂可让两位同学独立复读同一条，把分歧记录在自己的复核副本。

## 可复算的课堂操作

在仓库根目录运行：

```bash
python analyze.py stats examples/fictional.csv --out outputs/check
python analyze.py verify examples/fictional.csv examples/fictional_decisions.csv --out outputs/check
```

第一条命令生成 `phrase_frequencies.csv`。第二条用已写好的虚构参考判读演示引文核查，生成 `transport_coding.csv`。现场需要新一轮 AI 分析时使用上面的提示词，让 Codex 先写独立判读，再运行 verify。脚本返回非零状态时先检查输入、表头、引文及国家名。

## 教师备课：真实三国的历史复算

以下数字来自课前保存的三国摘要，采集日期为 **2026-12-01**。此处汇总自行计算的数值及摘要层判断。网页原材料来自 Campaign for Tobacco-Free Kids 的 Tobacco Control Laws，点击国家名可以定位原资料。

|国家（网页更新日期）|专题词数|smoking is prohibited 次数 / 每千词|designated smoking areas 次数 / 每千词|公共交通工具摘要初判|
|---|---:|---:|---:|---|
|[新加坡](https://www.tobaccocontrollaws.org/legislation/singapore/summary)（2025-01-01）|47|2 / 42.553|1 / 21.277|无法判断：提到交通设施，未交代车船内的规定|
|[马来西亚](https://www.tobaccocontrollaws.org/legislation/malaysia/summary)（2025-04-01）|100|3 / 30.000|1 / 10.000|全面禁烟：摘要的禁止表述覆盖所有公共交通|
|[菲律宾](https://www.tobaccocontrollaws.org/legislation/philippines/summary)（2022-05-23）|58|2 / 34.483|2 / 34.483|有条件限制：陆路及航空与公共船只的规定存在差别|

三国合计 205 词，两条短语分别命中 7 次和 4 次。表中三项政策判断均为摘要初判，待人工核验。对现时法律或具体交通工具有疑问时，应继续查看专题页及相应法律文本，记录资料版本。网站材料遵循[提供方版权说明](https://www.tobaccofreekids.org/copyright)。
