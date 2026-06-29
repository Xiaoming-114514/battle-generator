# 战役生成器 (Battle Generator)

基于 LLM 的架空历史战役创作工具，帮助作者写出**考据扎实、逻辑自洽**的战役。

## 功能

- **多轮引导提问** — LLM 扮演战役顾问，逐一提问完善背景（参战方、兵力、地形、补给、指挥官……）
- **联网资料调研** — 自动检索真实历史战例、兵种参数、地理信息，为架空战役提供考据依据
- **合理性验证** — 分析用户指定的战役结果是否符合战争逻辑，若不成立则给出具体建议
- **双输出** — 结构化战役档案（JSON/表格）+ 现代史叙风格记述
- **扩写入口** — 在生成结果上可随时调用 LLM 扩写指定段落

## 快速开始

### 环境要求

- **Python 3.10+**（需在 PATH 中，或已安装）

### 一键启动

```bash
# Windows — 双击 启动.bat
# 或命令行
python start.py

# macOS / Linux
python3 start.py
# 或
./start.sh
```

启动器会自动完成：
1. ✅ 检测 Python 版本
2. ✅ 首次运行时交互式配置 API Key（自动创建 `.env`）
3. ✅ 自动创建虚拟环境 `.venv/`
4. ✅ 自动检测并安装缺失依赖
5. ✅ 启动服务并自动打开浏览器

### 手动配置（可选）

如果不想用交互式引导，也可以手动创建 `.env`：

```bash
cp .env.example .env
# 编辑 .env，填入你的 API Key
```

- **DeepSeek API Key** — [https://platform.deepseek.com/api_keys](https://platform.deepseek.com/api_keys)
- **Tavily API Key** — [https://app.tavily.com/home](https://app.tavily.com/home)（免费额度 1000次/月）

### 高级用法

```bash
python start.py --port 9090       # 自定义端口
python start.py --no-browser      # 不自动打开浏览器
python start.py --config-only     # 仅配置 .env，不启动
python start.py --skip-deps       # 跳过依赖检测
```

## 使用流程

1. 输入战役初始草稿（越简略越好，系统会逐步引导）
2. 逐项回答战役顾问的提问
3. 启动联网调研，系统自动检索相关历史资料
4. 设定战役结果，系统验证合理性
5. 验证不通过 → 补充细节使结果合理化
6. 生成：结构化战役档案 + 史叙风格记述
7. 可选：扩写段落

## 项目结构

```text
battle-generator/
├── 启动.bat              ← Windows 一键启动
├── start.sh              ← Linux/macOS 一键启动
├── start.py              ← 启动器核心（路径自适应）
├── app/
│   ├── main.py           # FastAPI 入口
│   ├── config.py         # 配置加载
│   ├── session.py        # 会话管理
│   ├── deepseek.py       # DeepSeek API 封装
│   └── engine/
│       ├── questioner.py # 引导提问
│       ├── researcher.py # 联网调研
│       ├── validator.py  # 合理性验证
│       └── generator.py  # 输出生成
├── static/
│   ├── index.html        # 前端页面
│   └── app.js            # 前端逻辑
├── sessions/             # 会话存储目录
├── .env.example              # 环境变量模板
├── requirements.txt          # Python 依赖
├── LICENSE                   # MIT
└── 战役生成器-用户手册.pdf    # 完整使用手册（含 API 配置、工作流、常见问题）
```

## License

MIT
