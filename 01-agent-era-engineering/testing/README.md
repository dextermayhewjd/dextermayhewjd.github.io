# 框架工程师怎样写测试

先写清框架对调用方承诺的行为。给定什么配置或输入，通过哪个公开入口调用，使用者最终能观察到什么？用这句话决定测试的范围和断言。

| 分类入口 | 要回答的问题 | C01 的归类 |
| --- | --- | --- |
| [Scope · 测试范围](scope/README.md) | 验证一个组件、多个组件的交接，还是完整流程？ | [集成测试](scope/integration-testing/README.md)，验证 Harbor 工厂与 Dressage 后端能否配合。 |
| [Method · 测试写法](method/README.md) | 怎样验证约定，怎样组织用例？ | 通过真实工厂调用后端并断言效果，用[参数化](method/parameterization.md)复用同一测试的四组输入。 |

C01 要防住的故障是[调用签名不兼容](scope/integration-testing/call-signature-compatibility.md)。即使只运行一组输入，它验证的仍是两个组件之间的交接。

公开依据可查 Google 工程书对测试范围和公开入口的说明，以及 Python 对公开 API 返回值、副作用和异常的兼容性政策。[Google · 测试范围](https://abseil.io/resources/swe-book/html/ch11.html#test_scope) · [Google · 通过公开接口测试](https://abseil.io/resources/swe-book/html/ch12.html) · [Python · PEP 387](https://peps.python.org/pep-0387/#backwards-compatibility-policy)
