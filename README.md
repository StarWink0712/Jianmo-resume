# 简墨 Jianmo Resume

本地简历编辑器，支持中文、英文及混合排版，预览并导出无水印 PDF。无需账号，内容和 PDF 均在本机保存、处理。

[启动](#启动) · [版式模板](#版式模板) · [简历示例](#examples) · [English](#english)

<a id="中文"></a>
## 功能

- 管理多份简历：新建、搜索、复制、重命名和删除。
- 自由组织模块：教育、实习、项目、技能、获奖、学术、竞赛及自定义内容。
- 调整模板、主题色、字号、页边距和模块间距，支持头像裁剪。
- 自动保存，通过 `.resume.zip` 工程备份迁移简历。

![编辑器与 PDF 预览](docs/images/resume-editor.jpg)

## 启动

支持 **Windows 11 x64** 和 **macOS Apple Silicon**，需要 **64 位 Python 3.12+** 和 Git。无需完整 TeX、WSL 或 C++ 工具链；Intel Mac 暂不支持。

```bash
git clone https://github.com/StarWink0712/Jianmo-resume.git
cd Jianmo-resume
```

**Windows（PowerShell）**

```powershell
py -3 scripts/bootstrap.py
```

**macOS**

```bash
sh scripts/start-local.sh
```

macOS 如未安装 Python，可通过 [Homebrew](https://brew.sh/) 运行 `brew install python`。

首次启动需联网安装依赖和排版引擎，以后可加 `--offline` 离线启动。端口被占用时加 `--port 8775`。

启动后打开 [http://127.0.0.1:8770/](http://127.0.0.1:8770/)，不要直接打开 `web/index.html`。使用期间保持终端运行，按 `Ctrl+C` 退出；下载文件建议使用 Edge 或 Chrome。

Windows 如遇 `CreateAppContainerProfile failed: 0x80070005`，可在每次启动时加 `--no-sandbox`：

```powershell
py -3 scripts/bootstrap.py --no-sandbox
```

此模式以当前 Windows 账户权限运行 TeX，只处理可信简历；依赖已缓存时可同时加 `--offline`。

## 版式模板

| 模板 | 排版 |
| --- | --- |
| 经典单栏 | 居中页眉、章节分隔线 |
| 商务单栏 | 左对齐、黑白排版，机构与职位分行 |
| 现代简约 | 主题色姓名、短强调线、章节侧边标记 |
| 学术多页 | 黑白排版、自然分页、续页姓名及页码 |

在“样式设置”中选择模板，切换保留正文、模块顺序和头像。主题色用于经典和现代模板。

## 使用

1. 编辑内置参考简历，或新建空白简历。
2. 填写内容；用 `B`、`I`、列表按钮设置格式，`Shift+Enter` 换行。
3. 点击“保存并预览”，再“导出 PDF”。

参考简历可删除，刷新或重启不会恢复。工程备份通过“导入工程”创建新副本，不覆盖原稿；不支持导入 PDF 或 Word。

简历数据位于 `.local-data/`，排版引擎与缓存位于 `.runtime/`。

### 简历库

![简历管理](docs/images/resume-library.jpg)

<a id="examples"></a>
## 简历示例

以下内容均为虚构，点击图片查看 PDF，工程文件可直接导入。

| Java 开发 | 算法工程师 | 测试工程师 |
| --- | --- | --- |
| [![Java 简历预览](examples/previews/java-developer.png)](examples/previews/java-developer.pdf) | [![算法简历预览](examples/previews/algorithm-engineer.png)](examples/previews/algorithm-engineer.pdf) | [![测试简历预览](examples/previews/test-engineer.png)](examples/previews/test-engineer.pdf) |
| [工程文件](examples/backups/java-developer.resume.zip) | [工程文件](examples/backups/algorithm-engineer.resume.zip) | [工程文件](examples/backups/test-engineer.resume.zip) |

<a id="english"></a>
## English

A local resume editor with Chinese, English, and mixed-language typesetting. It saves content locally and exports watermark-free PDFs without an account.

Requirements: Windows 11 x64 or macOS Apple Silicon, 64-bit Python 3.12+, and Git. Clone the repository and use the Windows or macOS command above. The first launch needs internet access; add `--offline` for later offline launches.

Open [http://127.0.0.1:8770/](http://127.0.0.1:8770/), not the HTML file. Keep the terminal running. On Windows, `--no-sandbox` runs TeX with your account's permissions; use it only for trusted content and include it on each launch.

Choose classic, business, modern, or academic layouts in **样式设置**. Click **保存并预览** to update the PDF, then **导出 PDF**. Export a `.resume.zip` backup and use **导入工程** to import it as a new copy. PDF and Word imports are not supported.

## 许可证 / License

[MIT](LICENSE) · [字体 / Fonts (OFL)](assets/fonts/README.md) · [PDF.js (Apache-2.0)](web/vendor/pdfjs/README.md) · [TeX 资源 / TeX Resources](runtime/README.md)
