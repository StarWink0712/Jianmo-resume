# 排版运行环境

简墨使用 XeLaTeX 和 xdvipdfmx 在本机生成 PDF，无需安装完整 TeX。

- `tex-support.tar.xz` 包含所需宏包、格式源文件和 TeX 许可证。
- `tex.lock.json` 记录 macOS 引擎版本、下载地址和解包路径。
- `locks/windows-x64.json` 记录 Windows 引擎及其运行库。
- 字体及许可证位于 `../assets/fonts/`。

首次启动将引擎安装到 `.runtime/<系统>/releases/<版本>/`，生成排版格式后测试一次 PDF 输出。以后直接复用；内容缓存不会因修改应用源码而触发重新安装。

下载的引擎包保存在 `.runtime/engine-cache/`。在依赖和引擎已经安装的电脑上，启动时添加 `--offline` 即可离线使用。

Windows 默认使用 AppContainer 隔离排版进程。处理可信的本地简历时，可以用 `py -3 scripts/bootstrap.py --no-sandbox`，每次启动都需带上该参数。

TeX 支持资源来自 [TeX Live](https://tug.org/texlive/)，保留各组件的许可证。安装后的许可证目录为 `licenses/texlive/`；字体使用 SIL OFL 1.1。
