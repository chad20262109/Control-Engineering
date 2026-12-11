# CadAgent Skill 合同

本页为当前源码的查证索引，维护日期 2026-10-22。仓库根由本次工作区确定，不固定某个用户、工程或安装目录。

## 所有权与发现

| 内容 | 源码入口及边界 |
| --- | --- |
| 内置知识源 | Backend `services/agent-runtime/skills/`；CadAgent 分类为 `CAD_API/`、`业务/`，其他 App 包可能仍为直接子目录 |
| 当前个人库 | 当前可信账户的 `%LOCALAPPDATA%/CadAgent/desktop/skills/accounts/<账户编号>/personal/`；产品参考包放入后也按 personal 读取，不设置 shared 或新的 builtin 读取层 |
| Local 历史源码快照 | `skills/cadagent/`、`sources.json`；保留来源证据，不作为当前 personal 缺失时的读取回退，不盲目清理差异 |
| 正式打包 | Local `scripts/build/cadagent-product.mjs` 的 `prepareSkills`、`validSkillSourceFiles`；Backend 源身份由 `cadagent-backend-source.mjs` 固定，改工作区不等于 Git 材料已发布 |
| 项目外置包 | 当前映射工程的 `.agents/skills/<package_path>`，不是内置更新目录 |
| Local 发现与读取 | `internal/skillcatalog/sources.go`、`library.go`、`content_version.go`、`read_errors.go` |
| Backend 原生发现 | `services/agent-runtime/internal/agent/skill_loader.go`、`skill_catalog_native.go`，不是 CadAgent Local 的同一加载器 |
| Agent 行为与工具 | Backend `services/agent-runtime/apps/cadagent.yaml`；其 `skills: []` 不代表可以忽略其他 App 的原生加载器 |

当前 Local 引用包含 `source`（project/personal）、完整 `package_path` 与稳定 `name`，可信账户、设备及项目映射身份由运行时产生。分组后例为 `CAD_API/cad-execution-2026`，不是把 `CAD_API/` 拼入名称。统一有效目录按 project→personal 处理同名覆盖；被项目同名包覆盖的 personal 项不再列出或用于新读取，query/source 过滤和精确路径都不能绕过覆盖。同来源重名保留候选并用包路径消歧，明确来源或路径失败不能换另一份同名包。覆盖不修改文件，项目包移除后 personal 项恢复，无绑定项目时按 personal 读取；已有冻结输入保留。旧 builtin/shared 引用不作为新读取来源。

产品参考包的 Backend 编写源与用户实际读取库分开。仅在用户授权的交付范围内，将选定包复制到当前可信账户的 personal；只写不存在的目标，已有目标保留并报告冲突。构建、启动、登录或刷新不自动复制、补回或覆盖。新增 Backend 包不等于个人库或已安装客户端已更新；正式打包还须核对实际白名单和冻结的 Backend Git 材料。

## Frontmatter 与条件

最小包：

```yaml
---
name: example-method
description: 用明确条件说明何时使用及提供什么知识。
---
```

只有确实需要时才增加条件，例如专门的 Windows COM 方法：

```yaml
---
name: example-com-method
description: 编写 Windows AutoCAD COM 调用时核对参数类型。
platforms: [windows]
metadata:
  cadagent:
    kind: capability
    requires_tools: [script_list]
  version: "1"
---
```

`platforms` 在顶层，只接受 `windows`、`linux`、`darwin`，平台为 OR。`metadata.cadagent.requires_tools`、`requires_toolsets` 均为 AND 条件，工具组须由实际服务端配置且其全部成员位于最终工具集合；当前 CadAgent 未配置可随意填写的 `cad` 工具组。条件只限制发现/读取，不授予执行权限。

每个条件列表至多 128 项；每项非空、至多 128 UTF-8 字节，无重复、空白或控制字符。`metadata.cadagent.platforms`、`conditions`、`requires_any_tools`、`requires_any_toolsets` 不是支持语法。

名称非空且至多 256 UTF-8 字节，description 至多 4096 字节；作者应提供非空说明方便发现，但当前 Local 解析器不因空 description 单独拒包。`SKILL.md` 元数据读取上限 256 KiB。资源单文件至多 8 MiB、全包至多 16 MiB、至多 512 文件。准确限制与解析细节查 Local `internal/skillcatalog/library.go`、`conditions.go` 及 `internal/skillcontract/conditions.go`。

`related_skills`、`metadata.version`、`metadata.cadagent.kind` 等普通元数据可保留；它们不是依赖导入或权限开关。`content_version` 是运行时根据入口及已读资源计算的摘要，不由作者手填，也不等价于全包不可变锁。别用 Codex 通用校验器对额外 frontmatter 字段的限制拒绝 CadAgent 支持字段。

## 模型可调用工具

以 Local `internal/execution/skilltools/tool.go` 的当前 descriptor 为准：

| 工具 | 实际参数与作用 |
| --- | --- |
| `skills_list` | 可选 `query`、`source`；发现目录，不授予工具 |
| `skills_read` | 必填 `name`；可选 `source`、`package_path`、`file_path`、`mode`（read/list/overview）、`start_line/end_line`、`page_start/page_end`、`sheet/cell_range`；范围组合按当前 Schema |
| `skills_manage` | 必填 `name`、`action`（create/patch/write_file）；可选 `package_path`、`file_path`、`content`、`old_string/new_string`；只修改当前项目包，write_file 仅新增，patch 唯一匹配，不支持删除/覆盖动作；当前模型 Schema 没有 source 参数 |

模型参数没有底层 `ref`、`device_id`、`workspace_id`、`sha256`、`offset` 或授权字段。`skills.list/read/manage` 是内部协议名，不能写成当前模型的工具调用。

读取 personal 可以没有绑定工程；写项目包必须绑定当前工程并走当前权限与 Call 准入。旧 `from_name/from_package_path` 虽仍出现在 descriptor 中，但内置派生入口已停用，不能再调用它复制参考包。需要参考已有知识时先精确读取，再用 create 写出新的项目 SKILL.md，按需用 write_file 新增文本引用；这不等于完整复制原包，不能宣称二进制资源已交付。个人库写入和整包二进制导入不是当前 skills_manage 能力，不用通用文件工具或脚本绕过其范围。

create 要求正文 frontmatter 的 name 与请求 name 完全一致，当前项目已有同名包时按不区分大小写的检查拒绝创建；目标目录已存在也拒绝。personal 的同名包不阻止创建项目包，但新建后当前项目有效目录只暴露项目项，personal 原文件保留；借鉴同名 personal 参考时，创建前读齐本次所需引用，创建后不能再按原来源补读。来源覆盖按与读取相同的精确 name 匹配，不改变已有名称大小写语义。改已有包前先按精确来源和路径读回，patch 只接受唯一出现的 old_string；write_file 不能覆盖既有文件。

普通程序沿 `script_write`、`script_list`、`script_run`、`script_start`、`script_poll`，当前参数查 `internal/execution/fletscripts/contract/schemas.json`。长请求观察原 `job_id`；unknown 不重放。`cadagent_tools.skills_read` 如实际开放可用于读取，但 `skills_manage` 等写管理留给主 Agent，不在 Python 内嵌套 script_* 或控制/审批。

## 验证入口

改内置分组与加载后，根据实际受影响范围选择：

```powershell
# Local 根目录，只运行相关包
go test -p 1 ./internal/skillcatalog ./internal/skillcontract ./internal/execution/skilltools -count=1
node --test scripts/build/cadagent-product.test.mjs scripts/build/cadagent-backend-source.test.mjs

# Backend 根目录，沿当前模块路径核对
go test ./services/agent-runtime/internal/agent -run 'Test(LocalSkillBackend|SkillCatalog)' -count=1
```

这些命令不等于运行真实模型或 CAD。文件迁移检查旧路径消费者、包内链接、字节/hash清单；资源导出与引用保持同一包来源。正式构建要显式冻结 Backend Git 材料，不为通过测试擅自提交混合工作区、部署或更新安装版。
