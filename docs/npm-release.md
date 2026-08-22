# 发布 EVA CLI npm 包

本文是维护者和大模型执行 npm 发布时必须遵循的操作手册。目标是发布一个
启动器包、四个原生平台包和一个 Codex Skill 包，让用户无需安装 Python 即可
运行 `eva`，并可显式安装 EVA Skill。

## 包与发布顺序

同一个版本必须发布以下六个 public scoped packages：

1. `@evatick/cli-darwin-arm64`
2. `@evatick/cli-darwin-x64`
3. `@evatick/cli-linux-x64`
4. `@evatick/cli-win32-x64`
5. `@evatick/cli`
6. `@evatick/skill`

四个平台包必须全部发布并能通过 `npm view` 查到之后，才能发布启动器包；
启动器可查询后才能发布 Skill 包。启动器使用精确版本的
`optionalDependencies`，Skill 使用精确版本的 CLI dependency。缺少任一依赖
都会造成安装不完整。npm 版本不可覆盖；发生部分发布时修复问题并发布新的
补丁版本，不要尝试重发已经存在的同版本包。

## 前置条件

- 工作区必须干净，并位于准备发布的 commit。
- `pyproject.toml` 和 `evatick_cli/__init__.py` 中的版本必须一致。
- 发布账号必须有 `@evatick` scope 的 public package 发布权限并启用 2FA。
- 本机直接发布前运行 `npm whoami`，不得把 token 写入仓库或输出到日志。
- GitHub Actions 首次发布需要仓库 secret `NPM_TOKEN`。它应是权限最小化、
  允许发布这些包且按组织安全策略处理 2FA 的 granular access token。
- 六个包首次存在于 npm 后，应配置 trusted publishing，并删除长期写 token。

## 版本和本地验证

修改两个版本位置后，运行：

```shell
python -m pip install -e '.[test,npm]'
python -m pytest -q
python -m build
python ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/eva
git diff --check
```

只在目标 OS/CPU 上构建对应的 PyInstaller executable，不允许交叉构建。示例：

```shell
python scripts/build_npm_executable.py \
  --target darwin-arm64 \
  --output-dir dist/native
dist/native/eva-darwin-arm64 version
```

正式发布使用 `.github/workflows/npm-release.yml` 的四平台矩阵。它会构建并直接
执行各平台 executable，汇总后生成 `dist/npm` 下的六个包，检查 tarball，再按
规定顺序发布。不要用未经该 workflow 验证的本地交叉编译产物替代它们。

## 检查即将发布的内容

若已有四个平台构建产物，可在本地生成并审计 package：

```shell
python scripts/build_npm_packages.py \
  --artifacts dist/native \
  --output dist/npm
python scripts/build_npm_skill_package.py --output dist/npm/skill

for package_dir in dist/npm/cli-* dist/npm/cli dist/npm/skill; do
  npm pack --dry-run "$package_dir"
done

test -x dist/npm/cli-darwin-arm64/bin/eva
test -x dist/npm/cli-darwin-x64/bin/eva
test -x dist/npm/cli-linux-x64/bin/eva
```

逐个确认 `npm pack --dry-run` 只包含预期的 executable、manifest、README、
LICENSE、第三方声明和第三方 license texts。不得包含配置文件、API key、
`.npmrc`、源码工作区、测试数据或其他凭据。确认四个平台 manifest 的
`os`/`cpu` 正确，所有 package 的版本与项目版本完全一致。

GitHub Actions artifact 传递不保留 executable bit。`publish` job 必须在
`npm publish` 前对三个 Unix executable 和 JavaScript launcher 重新执行
`chmod +x`；不得删除 `.github/workflows/npm-release.yml` 中的恢复步骤。

## 首次发布

首次发布时 package 尚不存在，无法预先绑定 trusted publisher。推荐流程：

1. 在 npm 创建或确认 `@evatick` scope，并确认维护者权限与 2FA。
2. 创建仅用于首次 bootstrap 的 granular token，保存为 GitHub Actions secret
   `NPM_TOKEN`；绝不写入文件或命令行参数。
3. 提交并推送发布 commit。
4. 在干净的 main 分支 commit 上创建并推送 `npm-vX.Y.Z` tag：

   ```shell
   git tag -a npm-vX.Y.Z -m "Release npm packages X.Y.Z"
   git push origin main
   git push origin npm-vX.Y.Z
   ```

5. 观察 `npm-release.yml`，确认四个平台 build 均成功，并按平台包、启动器、
   Skill 的顺序发布。
6. 按下一节为六个包配置 trusted publishing，然后从 GitHub 删除
   `NPM_TOKEN` secret 并撤销 bootstrap token。

也可以从 GitHub Actions 手动运行 workflow，并将 `publish` 设为 `true`。这只
适用于发布 commit 已经在默认分支、版本尚未存在且认证已正确配置的情况。

## 配置后续无 token 发布

对六个已经存在的包分别配置 GitHub Actions trusted publisher：

- GitHub owner：`xiaochaohit`
- repository：`evatick-cli`
- workflow filename：`npm-release.yml`
- environment：`npm`
- allowed action：`npm publish`

可以在 npm 网站配置，也可以在已交互登录且启用 2FA 的环境使用 npm 11.19
或更高版本执行。以下命令固定使用已验证的 11.19.0，避免旧 CLI 漏掉当前必填
的 `allowed action`：

```shell
for package_name in \
  @evatick/cli-darwin-arm64 \
  @evatick/cli-darwin-x64 \
  @evatick/cli-linux-x64 \
  @evatick/cli-win32-x64 \
  @evatick/cli \
  @evatick/skill
do
  npx --yes npm@11.19.0 trust github "$package_name" \
    --repo xiaochaohit/evatick-cli \
    --file npm-release.yml \
    --env npm \
    --allow-publish \
    --yes
done
```

每个包都必须报告 trust relationship 创建成功。配置完成后，后续
`npm-vX.Y.Z` tag 由 workflow 的 OIDC `id-token: write` 权限获得短期凭据，
不需要 `NPM_TOKEN`。修改 workflow 文件名、GitHub environment、仓库 owner 或
repository 后，必须同步更新六个 trusted publishers。

## 发布后验证

workflow 成功后仍必须执行：

```shell
npm view @evatick/cli version optionalDependencies --json
npm view @evatick/cli-darwin-arm64 version --json
npm view @evatick/cli-darwin-x64 version --json
npm view @evatick/cli-linux-x64 version --json
npm view @evatick/cli-win32-x64 version --json
npm view @evatick/skill version dependencies --json

temporary_dir=$(mktemp -d)
npm install --prefix "$temporary_dir" @evatick/skill@X.Y.Z
"$temporary_dir/node_modules/.bin/eva" version
CODEX_HOME="$temporary_dir/codex" "$temporary_dir/node_modules/.bin/eva-skill" install
CODEX_HOME="$temporary_dir/codex" "$temporary_dir/node_modules/.bin/eva-skill" status
```

至少在当前平台完成一次全新 registry 安装。随后检查 npm package 页面、发布
时间、public visibility、repository 链接和 provenance。记录 workflow URL 与
验证结果，再宣布发布完成。

## 故障处理

- 任一 native build 或 executable smoke test 失败：停止发布，修复后重新运行。
- package 内容检查失败：停止发布，不要依赖 `npm unpublish` 补救。
- 平台包只发布了一部分：不要发布启动器或 Skill；修复并将整个项目升补丁版本。已发
  的旧平台包可以保留，但不能被新启动器引用。
- 启动器已发但某平台包缺失：立即修复并发布全套新补丁版本，在发布说明中
  标明受影响版本。
- Skill 已发但匹配版本 CLI 缺失：立即修复并发布全套新补丁版本。
- `ENEEDAUTH`：检查 `npm whoami`、GitHub secret 或六个 trusted publisher 的
  owner/repository/workflow 文件名；不要把 token 粘贴到聊天或日志。
- `E403`：检查 scope 权限、2FA、版本是否已存在以及 package 是否为 public。
