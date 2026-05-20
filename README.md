# MDT 时间轴对齐器 / MDT Timeline Aligner

## 产品定位

医务处 / 会诊协调员专用工具：输入多专科会诊（MDT）记录，自动检测结论间的逻辑时序冲突，输出带时间轴可视化的冲突报告 PDF，供医务处存档与后续确认。

## 核心功能

- **时序冲突检测**：支持环检测（循环依赖）与逆序检测（时间戳违背）
- **降级路径**：LLM 不可用时自动切换为正则匹配降级
- **可视化输出**：时间轴图（matplotlib）+ 冲突报告 PDF（ReportLab）
- **CLI 交付**：一条命令完成全流程

## 最小数据契约

输入 JSON 字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| `consult_id` | string | 会诊记录唯一标识 |
| `dept_name` | string | 科室/专科名称 |
| `doctor_name` | string | 主诊医师姓名 |
| `input_time` | string | ISO8601 时间戳 |
| `record_content` | string | 会诊结论正文 |
| `dependency_mention` | string/null | 依赖关系表述（如"待B科意见"） |

## MVP 验收故事

输入一场含 4 个专科的 MDT 会诊 JSON 记录包 → 系统输出"发现 3 处逻辑时序矛盾"报告 → 委员据此与相关专科确认后，医务处存档。

## 技术栈

- Python 3.10+
- ReportLab（PDF 生成）
- matplotlib（时间轴可视化）
- Pydantic（数据验证）
- LLM API（依赖抽取，可降级为正则）

## 使用方法

```bash
# 安装依赖
pip install -r requirements.txt

# 准备 .env（可选，LLM 模式）
# ANTHROPIC_API_KEY=sk-...

# 运行（标准模式）
python -m src.main --input data/sample_mdt_4dept.json --output ./output

# 运行（正则降级模式，禁用 LLM）
python -m src.main --input data/sample_mdt_4dept.json --output ./output --no-llm
```

## 输出说明

- `output/conflict_report.pdf`：冲突报告，含冲突列表与统计摘要
- `output/timeline.png`：时间轴可视化图，红色节点为冲突点

## 项目结构

```
mdt-timeline-aligner/
├── src/
│   ├── parser/       # 数据解析模块
│   ├── engine/       # 冲突检测引擎
│   └── output/       # 报告生成模块
├── data/             # 样例数据
├── tests/            # 测试套件
├── README.md
└── requirements.txt
```

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |