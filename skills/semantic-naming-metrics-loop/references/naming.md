# 按载体适配命名

语言风格是默认值，项目规范优先（不能违反语言语法和既有公共契约）。以下为惯例而非所有框架通用规则。

| 载体 | 常用命名 | 示例 | 注意 |
|---|---|---|---|
| SQL 列别名 | snake_case | `avg_balance_usd` | 核实方言、保留字和币种；显式 AS |
| Python 变量/函数 | snake_case | `response_rate_pct` | 类型通常 CapWords；常量通常 UPPER_CASE |
| Go 字段/变量 | MixedCaps | `UserID` / `userID` | 首字母决定导出性；初始缩略词常保持统一大小写 |
| C# 公共属性 | PascalCase | `UserId` | private field 等按项目规定；不要机械套用 SQL 格式 |
| TypeScript 属性 | camelCase 常见 | `responseRatePct` | 类型名常 PascalCase；JSON 外部字段可保持 snake_case |
| OpenTelemetry 遥测 | 点分命名空间 | `app.request.duration` | 使用对应协议单位元数据，按规范定义，不重复已有资源属性 |
| Prometheus 遥测 | 下划线、基准单位及类型后缀 | `http_request_duration_seconds` | counter 等类型规则按规范；与 OTel 不是同一命名规则 |

避免直接把数据库名转换大小写后就宣称语义一致。相同对象的 API 字段可能因兼容契约必须保留旧名，通过映射表达内部语义。

## 资料来源
- DuckDB: https://duckdb.org/docs/stable/sql/dialect/keywords_and_identifiers
- Python PEP 8: https://peps.python.org/pep-0008/
- Go: https://google.github.io/styleguide/go/decisions
- C#: https://learn.microsoft.com/en-us/dotnet/csharp/fundamentals/coding-style/identifier-names
- OpenTelemetry: https://opentelemetry.io/docs/specs/semconv/general/naming ; https://opentelemetry.io/docs/specs/semconv/general/metrics
- Prometheus: https://prometheus.io/docs/practices/naming/
- Decision-driven metrics: https://abseil.io/resources/swe-book/html/ch07.html
- TypeScript camelCase 为常见默认而非语言强制规范；项目有约束时优先核实。
