# FlightIQ 数据文件

请将以下两个 CSV 文件放入本目录后再运行模型训练。

## first-data.csv — 准点表现数据 (On-Time Performance)

- **来源**: [BTS On-Time Performance](https://www.transtats.bts.gov/Tables.asp?DB_ID=120) (美国交通统计局)
- **规模**: 约 230 万行，2023 Q1
- **每行**: 一条航班记录

主要列：

| 列名 | 说明 |
|------|------|
| MktCarrier | 航司代码 (AA, DL, WN, UA, AS, B6, NK, F9, HA, G4) |
| Origin | 起飞机场 IATA (如 JFK, LAX, ORD) |
| Dest | 到达机场 IATA |
| FlightDate | 日期 YYYY-MM-DD |
| DayOfWeek | 1=周一 … 7=周日 |
| CRSDepTime | 计划起飞时间 HHMM (如 800, 1430) |
| ArrDelay | 到达延误分钟 (负=提前) |
| DepDelay | 起飞延误分钟 |
| Cancelled | 1=取消, 0=未取消 |
| CarrierDelay, WeatherDelay, NASDelay, SecurityDelay, LateAircraftDelay | 各原因延误分钟 |
| Distance | 飞行距离 (英里) |

## second-data.csv — 消费者投诉数据 (Consumer Complaints)

- **来源**: [DOT Air Travel Consumer Report](https://www.transportation.gov/airconsumer)
- **规模**: 2024 Q1，每航司一行

主要列：

| 列名 | 说明 |
|------|------|
| Airline | 航司全称 (如 "American Airlines") |
| January_2024, February_2024, March_2024, April_2024 | 各月投诉数 |
| Q1_Total | Q1 投诉总数 |

---

若尚未下载数据，可先从 BTS 与 DOT 官网获取对应时间段的数据，并确保列名与上表一致。
