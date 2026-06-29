# PyPI 发布指南

本文件是 `butwhy` 从本地代码到 `pip install butwhy` 全球可用的完整发布流程。

> **关于名字**：PyPI 上 `why` 被 2017 年的废弃教材包占用，所以 PyPI 包名是
> `butwhy`，但 import 名保持 `why`。这和 `pip install Pillow` → `import PIL`
> 是同一个模式——包名和 import 名可以不同。

---

## 前置准备（一次性）

### 1. 注册 PyPI 账号

去 https://pypi.org/account/register/ 注册账号。

同时去 https://test.pypi.org/account/register/ 注册 TestPyPI 账号（用于发布前验证）。

### 2. 生成 API Token

PyPI 已不再支持密码上传，必须用 API Token。

1. 登录 https://pypi.org/manage/account/token/
2. 点击 "Add API token"
3. Scope 选 "Entire account"（第一个包用这个，以后可以选特定项目）
4. 复制 token（以 `pypi-` 开头），**只显示一次，存好**

TestPyPI 也同样操作：https://test.pypi.org/manage/account/token/

### 3. 配置 ~/.pypirc

在用户目录创建 `~/.pypirc`（Windows 是 `C:\Users\你的用户名\.pypirc`）：

```ini
[distutils]
index-servers =
    pypi
    testpypi

[pypi]
username = __token__
password = pypi-你的PyPI-token

[testpypi]
username = __token__
password = pypi-你的TestPyPI-token
```

> 注意：username 是 `__token__`（双下划线），不是你的用户名。

---

## 发布流程（每次发版）

### Step 1: 更新版本号

在 `pyproject.toml` 里改版本号：

```toml
version = "0.1.0"  →  version = "0.2.0"
```

同时在 `why/__init__.py` 里改：

```python
__version__ = "0.1.0"  →  __version__ = "0.2.0"
```

在 `CHANGELOG.md` 顶部添加新版本记录。

### Step 2: 跑测试

```bash
pytest -v
```

49 个测试全过才能继续。

### Step 3: 清理旧构建产物

```bash
rm -rf dist/ build/ *.egg-info why.egg-info
```

**这一步很重要**——如果 dist/ 里有旧版本的包，twine upload 会报错。

### Step 4: 构建

```bash
python -m build
```

生成两个文件：
- `dist/why-X.X.X-py3-none-any.whl` — wheel（推荐格式，预打包，安装快）
- `dist/why-X.X.X.tar.gz` — sdist（源码包，备选）

### Step 5: 验证

```bash
twine check dist/*
```

必须两个都 PASSED。如果报 warning，修了再重新构建。

### Step 6: 先发到 TestPyPI 验证

```bash
twine upload --repository testpypi dist/*
```

然后在**全新虚拟环境**里测试安装：

```bash
python -m venv test-env
test-env\Scripts\activate          # Windows
# source test-env/bin/activate     # Linux/Mac

pip install --index-url https://test.pypi.org/simple/ why

python -c "import why; print(why.__version__)"
why --version
python -m why --version

# 测试错误解释
python -c "import why; d={}; d['missing']"

deactivate
rm -rf test-env
```

全部正常才继续。如果有问题，在 TestPyPI 上可以反复上传同版本（PyPI 不行）。

### Step 7: 发布到正式 PyPI

```bash
twine upload dist/*
```

输入 token 密码（如果 .pypirc 配好了会自动读取）。

### Step 8: 验证全球可安装

```bash
python -m venv final-test
final-test\Scripts\activate

pip install why

python -c "import why; print(why.__version__)"
why --version

deactivate
rm -rf final-test
```

现在全世界任何人都可以 `pip install why` 了。

---

## 发版后

### 创建 GitHub Release

```bash
# 打 tag
git tag -a v0.1.0 -m "Release v0.1.0 — initial release"
git push origin v0.1.0
```

然后在 GitHub 仓库页面：
1. 点击 "Releases" → "Create a new release"
2. 选择刚推的 tag
3. 标题填 `v0.1.0`
4. 描述从 CHANGELOG.md 复制
5. 可以把 dist/ 里的 whl 和 tar.gz 作为附件上传

### 宣传

- 发推：截图 `import why` + 报错对比，配文 "I just `import why` and my Python errors explain themselves"
- 发 Reddit r/Python
- 发 Hacker News
- 发 V2EX
- 发知乎

---

## 版本号规则 (Semantic Versioning)

| 版本变化 | 什么时候用 | 例子 |
|---|---|---|
| Major (X.0.0) | 破坏性变更，不兼容旧 API | 0.x → 1.0 |
| Minor (0.X.0) | 新功能，向后兼容 | 0.1 → 0.2 |
| Patch (0.0.X) | Bug 修复 | 0.1.0 → 0.1.1 |

> 0.x.x 阶段，Minor 版本可以包含破坏性变更（因为 API 还没稳定）。1.0.0 之后必须严格遵守。

---

## GitHub Actions 自动发布（可选）

在 `.github/workflows/publish.yml` 配置自动发布：

```yaml
name: Publish to PyPI

on:
  release:
    types: [published]

jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install build twine
      - run: python -m build
      - run: twine check dist/*
      - run: twine upload dist/*
        env:
          TWINE_USERNAME: __token__
          TWINE_PASSWORD: ${{ secrets.PYPI_API_TOKEN }}
```

在 GitHub 仓库 Settings → Secrets → Actions 里添加 `PYPI_API_TOKEN`。

之后每次在 GitHub 创建 Release，自动发布到 PyPI。

---

## 常见问题

### Q: PyPI 说 "File already exists"

PyPI 不允许覆盖已上传的版本。必须升版本号重新构建上传。

### Q: twine upload 报 403 Forbidden

Token 不对，或者 token scope 不包含目标项目。重新生成 token。

### Q: 为什么 PyPI 名是 butwhy 但 import 名是 why？

PyPI 上 `why` 被 2017 年的废弃教材包占用了。`butwhy` 是可用的、好记的替代名。
这和 `pip install Pillow` → `import PIL`、`pip install opencv-python` →
`import cv2` 是同一个模式——包名和 import 名可以不同。

用户体验：`pip install butwhy` → `import why` → 报错被解释。一致且自然。

### Q: 构建报 license warning

确保 pyproject.toml 用的是新格式：
```toml
license = "MIT"                    # ✅ 新格式
license = {text = "MIT"}           # ❌ 旧格式，已废弃
```
并且不要在 classifiers 里加 `License :: OSI Approved :: MIT License`（新格式下会冲突）。
