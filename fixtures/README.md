# 虚构测试数据

`resumes/standard.json` 和 `resumes/english.json` 分别提供中文和英文测试简历。人物与机构均为虚构，链接使用保留域名 `example.com`。

`cases.json` 使用数组路径和 `set` 操作生成变体，覆盖模块排序、显隐、日期、链接、正文格式和头像。头像在内存中生成，不使用真人照片。

运行数据契约测试：

```bash
.venv/bin/python -m scripts.check_contracts
.venv/bin/python -m scripts.check_contracts --show nested-lists
```

安装排版引擎后，可运行 `.venv/bin/python -m scripts.check_pdf` 检查内置参考简历的 PDF 输出。
