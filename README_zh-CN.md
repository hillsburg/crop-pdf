# PDF 裁剪工具

一个带可视化预览和精确控制的 PDF 文档裁剪桌面应用程序。

## 功能特点

- **可视化裁剪框** - 直接在 PDF 预览上拖动边框定义裁剪区域
- **四边独立控制** - 上、下、左、右四边可分别设置裁剪比例
- **两种裁剪模式** - 全局统一模式对所有页面应用相同裁剪；单独页面模式可为每页单独设置
- **进度反馈** - 裁剪时显示实时进度条，支持取消操作
- **中英文界面** - 支持切换中文和英文界面

## 环境要求

- Python 3.8+
- PyMuPDF (`pip install pymupdf`)
- Pillow (`pip install Pillow`)

## 使用方法

- Windows. 我只安装了Python 3.10.10 版本。

```bash
python crop_gui.py
```

### 操作步骤

![zh_CN_IMG](img/load_pdf.png)

1. 点击 **打开 PDF** 加载 PDF 文件
2. 输入页码并点击 **跳转** 浏览页面
3. 拖动红色裁剪框的四边设置裁剪区域
4. 右侧面板显示裁剪比例（%），也可手动输入数值
5. 选择 **全局统一**（所有页面相同裁剪）或 **单独页面**（每页单独设置）
6. 点击 **应用到全部** 将当前比例复制到所有页面
7. 点击 **开始裁剪** 处理并保存裁剪后的 PDF

### 输出文件

裁剪后的文件保存在原文件同目录下，格式为 `xxx_cropped_yyyyMMdd_hhmmss.pdf`。

## 其他脚本

### `crop_pdf.py`

命令行 PDF 裁剪工具：

```bash
python crop_pdf.py <input.pdf> [output.pdf] [margin%]
```

### `extract_text.py`

提取 PDF 中的所有文字：

```bash
python extract_text.py <input.pdf> [output.txt]
```
