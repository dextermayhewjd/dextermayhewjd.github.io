# 参数化 · 用多组数据运行同一条测试

**什么时候用？** 同一个入口、同一套判断规则，需要覆盖多组数据。列出每组输入和对应预期，让同一段测试分别执行。每组都有独立的结果。单元测试、集成测试和端到端测试都可以使用这种写法。

**C01 怎么用？** Harbor 工厂调用 Dressage 预检。只运行“省略选项”这一例，也能发现签名不匹配。为了检查其他合法用法，测试再列入显式 `None`、空字典和非空字典。于是同一项集成测试采用了参数化写法。[C01 第 5.2 节 · 四组输入与共用断言](../../../00-repo-reading/repositories/dressage/implementation/harbor-026-upgrade/prs/001-harbor-026-compatibility/commits/01-environment-preflight.md#factory-preflight-cases)
