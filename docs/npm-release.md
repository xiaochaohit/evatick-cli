# 发布 EVA CLI npm 包

本文是维护者和大模型执行 npm 发布时必须遵循的操作手册。npm 发行由纯
Node.js CLI 包和 Codex Skill 包组成，不包含平台相关原生包。

## 包与发布顺序

同一个版本必须依次发布两个 public scoped packages：

1. `@evatick/cli`
2. `@evatick/skill`

Skill 使用 CLI 的精确版本 dependency。CLI 可查询后才能发布 Skill。npm 版本
不可覆盖；发生部分发布时修复问题并发布新的补丁版本。

## 适用范围

普通本地构建只执行本地构建、测试、版本一致性和包内容检查，不要求发布账号、2FA 或干净的发布 checkout。以下发布前置条件、推送、标签和发布步骤仅在用户任务包含发布时适用；阅读本手册不构成发布授权。

## 发布前置条件

- 工作区必须干净，并位于准备发布的 commit。
- `pyproject.toml` 和 `evatick_cli/__init__.py` 中的版本必须一致。
- 发布账号必须有 `@evatick` scope 的 public package 发布权限并启用 2FA。
- 本机直接发布前运行 `npm whoami`，不得把 token 写入仓库或输出到日志。
- GitHub Actions 首次发布需要权限最小化的 `NPM_TOKEN`；两个包首次发布后应
  配置 trusted publishing 并删除长期 token。

## 本地验证

```shell
python -m pip install -e '.[test,npm]'
python -m pytest -q
python -m build
python ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/eva
git diff --check

python scripts/build_npm_packages.py --output dist/npm/cli
python scripts/build_npm_skill_package.py --output dist/npm/skill
node dist/npm/cli/bin/eva.js version
node dist/npm/cli/bin/eva.js config show

for package_dir in dist/npm/cli dist/npm/skill; do
  npm pack --dry-run "$package_dir"
done
```

确认 tarball 只包含预期的 JavaScript、manifest、README、Skill 和许可证。不得
包含配置文件、API key、`.npmrc`、测试数据或其他凭据。两个 package 版本必须
与项目版本完全一致。

## 首次发布

1. 在 npm 创建或确认 `@evatick` scope，并确认维护者权限与 2FA。
2. 创建仅用于首次 bootstrap 的 granular token，保存为 GitHub Actions secret
   `NPM_TOKEN`；绝不写入文件或命令行参数。
3. 提交并推送发布 commit。
4. 在干净的 main 分支 commit 上创建并推送 `npm-vX.Y.Z` tag。
5. 观察 `npm-release.yml`，确认 CLI、Skill 按顺序发布。
6. 为两个包配置 trusted publishing，随后删除 secret 并撤销 bootstrap token。

## 配置后续无 token 发布

分别为 `@evatick/cli` 和 `@evatick/skill` 配置：

- GitHub owner：`xiaochaohit`
- repository：`evatick-cli`
- workflow filename：`npm-release.yml`
- environment：`npm`
- allowed action：`npm publish`

```shell
for package_name in @evatick/cli @evatick/skill; do
  npx --yes npm@11.19.0 trust github "$package_name" \
    --repo xiaochaohit/evatick-cli \
    --file npm-release.yml \
    --env npm \
    --allow-publish \
    --yes
done
```

## 发布后验证

```shell
npm view @evatick/cli version dependencies --json
npm view @evatick/skill version dependencies --json

temporary_dir=$(mktemp -d)
npm install --prefix "$temporary_dir" @evatick/skill@X.Y.Z
"$temporary_dir/node_modules/.bin/eva" version
CODEX_HOME="$temporary_dir/codex" "$temporary_dir/node_modules/.bin/eva-skill" install
CODEX_HOME="$temporary_dir/codex" "$temporary_dir/node_modules/.bin/eva-skill" status
```

至少完成一次全新 registry 安装，并检查 npm package 页面、发布时间、public
visibility、repository 链接和 provenance。

## 故障处理

- CLI 测试或 package 检查失败：停止发布，修复后重新运行。
- CLI 已发布但 Skill 失败：修复并发布全套新补丁版本，不要覆盖旧版本。
- `ENEEDAUTH`：检查 GitHub secret 或 trusted publisher 配置，不得输出 token。
- `E403`：检查 scope 权限、2FA、版本是否已存在以及 public visibility。
