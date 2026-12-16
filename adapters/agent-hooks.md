# Antigravity、TRAE 国内版与豆包工作

在源码仓库根目录运行下列命令，Windows 可将 python3 换成 py -3。前两条打印本机配置，第三条生成 ZIP，不修改助手设置。保留源码目录和 Python 环境，移动后重新生成。已有配置请合并，保留其他插件的处理器。

```sh
python3 adapters/agent_hook.py --config antigravity
python3 adapters/agent_hook.py --config trae
python3 adapters/doubao/package.py
```

- [Google Antigravity](https://antigravity.google/docs/hooks/?tab=ide) 将 comi-pet 组加入 ~/.gemini/config/hooks.json 顶层。模型调用前显示工作中，工具运行时显示名称，工具报错短暂提醒，Stop 结束本轮。
- [TRAE 国内版](https://docs.trae.cn/ide_hook-configuration-reference) 将生成的 hooks 按事件追加到 ~/.trae-cn/hooks.json 的 hooks 下，新文件可直接使用完整输出。提交提示、工具调用、确认请求和本轮结束会更新状态。
- [豆包工作](https://open.doubao.com/document/plugin-docs-center/04-hooks/integration-and-development-spec) 在电脑版「插件 · 技能 → 添加 → 上传插件」中选择 build/comi-pet.zip。仅个人插件支持 Hooks。插件随包携带状态脚本，Mac 需要 python3。提交任务、调用工具前后和本轮结束分别发送事件。仅保存会话哈希与状态，不记录工具名、对话或输出。没有独立的等待审批和失败事件。停用时移除个人插件。

重新加载助手，在可米的「工作联动」中查看来源。发起一次读文件任务，观察工作中和结束后的空闲状态。未收到事件时检查路径、配置和 Hooks 开关。移除新增命令即可停用。

仅传来源、状态、会话与工具标识及工具名，不保存提示词、参数、回复或报错正文。不会批准操作。Stop 仅表示结束。超过 4 Mi 字符的输入可能被忽略。豆包 macOS 2.38.20 实测可安装插件 1.0.2，安装后的脚本隔离回放通过，但两次工作任务均未观察到自动事件。当前仅供诊断，不能依赖它判断任务是否结束。若客户端提供 PLUGIN_DATA，comi-hook-state 仅记录最近执行阶段。

## English

Run the commands above from the source checkout. Merge the printed Antigravity group into ~/.gemini/config/hooks.json or append TRAE China handlers by event in ~/.trae-cn/hooks.json. Reload the host and try a file read. Keep Python and the checkout in place. For Doubao Work, the third command builds build/comi-pet.zip. Upload it as a private desktop plugin. Its Python hooks report submission, tool activity and turn end with hashed session IDs. On Doubao macOS 2.38.20 the installed scripts passed isolated replay, but no live events were observed in two work tasks. No prompts, tool arguments or replies are stored.
