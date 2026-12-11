---
name: cadagent-skill-creator
description: 为 CadAgent 创建、修改和校验 Skill 包；用于内置 CAD_API、业务 Skill 及明确获准的项目外置 Skill，核对 CadAgent 元数据、工具契约、来源、引用和打包消费者。供 Codex 编写 CadAgent Skill 时使用。
metadata:
  target: CadAgent
---

# CadAgent Skill 编写

本 Skill 由 Codex 使用，产物供 CadAgent 读取。先确认用户要维护的源码根及包来源；不把 Codex 自身的技能安装、工具名称或 `agents/openai.yaml` 当成 CadAgent 运行合同。

## 先核当前合同

读取 [CadAgent 合同与源码入口](references/cadagent-contract.md) 中本次相关的文件。Schema 和加载器以当前源码为准，参考中的路径是查证入口，源码不存在时明确待核，不按旧说明虚构能力。

产品参考包在 Backend 的 `services/agent-runtime/skills/` 维护；当前用户实际读取 project/personal，内置参考内容放入个人库后也按 personal 读取，没有 shared 或新的 builtin 读取层。Local 的 `skills/cadagent/` 是历史源码快照，不是当前个人库的回退来源。维护 Backend 源不等于更新个人库；按用户授权范围交付，复制只写不存在的目标，保留用户已有文件。正式打包时核对实际白名单与明确选定的 Backend Git 材料，保留其他包已有差异。按用户选定分类使用 `CAD_API/<skill-name>` 或 `业务/<skill-name>`。目录分类不进入 `name`，包内引用使用包内相对路径。

项目 `.agents/skills/` 是用户外置文件。内置更新不覆盖、派生、删除或修复这些文件；只有本轮明确授权外置维护时才操作指定项目包。安装目录、运行中服务、历史 Job 和工程成果不因修改 Skill 自动更新或重放。不要为了目录重组在系统提示词添加固定知识全文。

## 编写最小有效包

保留稳定的 `name` 与简明、可区分的 `description`。正文写适用范围、改变决策的知识及必要执行边界，按需链接 `references/`、`scripts/`、`assets/`；不复制通用提示词，不把单次故障升格为所有任务的固定审批流程。CAD API 知识与桥架、线缆等业务判据分开。

新包名称建议小写连字符并与叶目录同名；这是编写约定，不能据此拒绝运行时允许的现有名称。最小 frontmatter、条件语法和当前大小限制见合同参考。只声明缺少后确实无法使用该知识的工具或平台，不把完整脚本执行权限作为所有只读知识的前提；未知 toolset 不填入条件。

涉及代码示例时区分可直接运行的脚本与需已绑定文档的片段。只使用已核实的函数、参数和依赖；`script_list` 只返回已保存脚本元数据，不是解释器或宿主能力目录。COM 数值数组按具体成员签名构造，不能把对象数组、输出参数一律转成 R8。写入失败或结果未知先核原 Call/Job 与对象，修订 Skill 不意味着可以重试原业务。

运行时读取 Skill 和引用使用 `skills_list` / `skills_read`；修改项目 Skill 使用实际 `skills_manage` Schema，不向该工具添加 source 参数，不使用已停用的 from_name 派生入口。跨包按名称和真实来源读取，统一有效目录中 project 同名覆盖 personal，被覆盖项不再列出或用于新读取，精确来源和路径不能绕过覆盖；同来源重名用 package_path 消歧。不用 `../` 或服务器绝对路径。读取包内 Python 源码不等于它已安装到执行器的 import 路径。

## 校验与交付

运行本包的只读校验器，例如：

```powershell
python -X utf8 scripts/validate_cadagent_skill.py <实际Skill包目录>
```

它需要当前 Python 可用的 PyYAML，不自动安装依赖；检查 frontmatter、条件、包边界、资源大小、相对链接和 Python 语法。它不证明工具已开放、模型会遵循指令、CAD 几何正确或写入已保存。

按改动补充实际加载器、条件和打包测试，命令入口见合同参考。重组包时检查完整 `package_path`、名称读取、引用读取、资源导出、来源清单与正式打包白名单；不保留另一份同名旧包来掩盖迁移缺口。可执行示例先用合成输入和无副作用接收器验证；真实 CAD/Office 写入、保存、部署及安装更新仍按用户实际授权范围进行。

对复杂新包做一次独立场景审核：只提供用户请求、Skill 和必要原始资料，观察是否选对来源、按需读引用、保留条件/权限边界，以及是否误重放未知写入。报告准确修改路径、检查结果和未验证层次；源码、打包产物、实际加载、原生效果、保存及独立读回分别说明。
