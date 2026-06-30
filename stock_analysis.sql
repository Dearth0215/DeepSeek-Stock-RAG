-- ============================================================
-- 股票分析系统 — MySQL 建表脚本
-- 日期：2026-06-30
-- ============================================================

-- 1. 创建数据库
CREATE DATABASE IF NOT EXISTS stock_analysis
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE stock_analysis;


-- ============================================================
-- 股票基础信息表
-- ============================================================
DROP TABLE IF EXISTS stocks;
CREATE TABLE stocks (
    id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY  COMMENT '主键',
    stock_code      VARCHAR(10)   NOT NULL                      COMMENT '股票代码（如 600519）',
    stock_name      VARCHAR(50)   NOT NULL                      COMMENT '股票名称（如 贵州茅台）',
    exchange        ENUM('SH','SZ','BJ','HK','US') NOT NULL     COMMENT '交易所（上海/深圳/北京/香港/美股）',
    market          ENUM('主板','创业板','科创板','北交所','港股','美股') NOT NULL COMMENT '交易板块',
    industry        VARCHAR(50)   DEFAULT NULL                  COMMENT '所属行业',
    listing_date    DATE          DEFAULT NULL                  COMMENT '上市日期',
    total_shares    BIGINT UNSIGNED DEFAULT 0                   COMMENT '总股本（股）',
    circulating_shares BIGINT UNSIGNED DEFAULT 0               COMMENT '流通股本（股）',
    status          ENUM('正常','ST','*ST','退市','停牌') DEFAULT '正常' COMMENT '股票状态',
    created_at      DATETIME      DEFAULT CURRENT_TIMESTAMP    COMMENT '创建时间',
    updated_at      DATETIME      DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',

    UNIQUE KEY uk_stock_code (stock_code),
    INDEX idx_exchange (exchange),
    INDEX idx_industry (industry),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='股票基础信息表';


-- ============================================================
-- 每日行情数据表（核心分析数据）
-- ============================================================
DROP TABLE IF EXISTS stock_daily_prices;
CREATE TABLE stock_daily_prices (
    id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY  COMMENT '主键',
    stock_id        BIGINT UNSIGNED NOT NULL                    COMMENT '关联 stocks.id',
    trade_date      DATE            NOT NULL                    COMMENT '交易日期',

    -- 核心价格
    open_price      DECIMAL(10,2)   NOT NULL                    COMMENT '开盘价',
    high_price      DECIMAL(10,2)   NOT NULL                    COMMENT '最高价',
    low_price       DECIMAL(10,2)   NOT NULL                    COMMENT '最低价',
    close_price     DECIMAL(10,2)   NOT NULL                    COMMENT '收盘价',
    pre_close_price DECIMAL(10,2)   DEFAULT NULL                COMMENT '前收盘价',

    -- 涨跌
    change_amount   DECIMAL(10,2)   DEFAULT NULL                COMMENT '涨跌额',
    change_pct      DECIMAL(7,3)    DEFAULT NULL                COMMENT '涨跌幅（%）',

    -- 成交量与成交额
    volume          BIGINT UNSIGNED DEFAULT 0                   COMMENT '成交量（股）',
    amount          DECIMAL(16,2)   DEFAULT 0.00                COMMENT '成交额（元）',

    -- 换手与振幅
    turnover_rate   DECIMAL(7,3)    DEFAULT NULL                COMMENT '换手率（%）',
    amplitude       DECIMAL(7,3)    DEFAULT NULL                COMMENT '振幅（%）',

    -- 均线（当日计算，便于快速查询）
    ma_5            DECIMAL(10,2)   DEFAULT NULL                COMMENT '5日均线',
    ma_10           DECIMAL(10,2)   DEFAULT NULL                COMMENT '10日均线',
    ma_20           DECIMAL(10,2)   DEFAULT NULL                COMMENT '20日均线',
    ma_60           DECIMAL(10,2)   DEFAULT NULL                COMMENT '60日均线',
    ma_120          DECIMAL(10,2)   DEFAULT NULL                COMMENT '120日（半年线）',
    ma_250          DECIMAL(10,2)   DEFAULT NULL                COMMENT '250日（年线）',

    -- 市盈率 / 市净率
    pe_ratio        DECIMAL(10,3)   DEFAULT NULL                COMMENT '市盈率（PE）',
    pb_ratio        DECIMAL(10,3)   DEFAULT NULL                COMMENT '市净率（PB）',

    created_at      DATETIME        DEFAULT CURRENT_TIMESTAMP   COMMENT '创建时间',

    UNIQUE KEY uk_stock_date (stock_id, trade_date),
    INDEX idx_trade_date (trade_date),
    INDEX idx_close_price (close_price),
    INDEX idx_volume (volume),
    INDEX idx_change_pct (change_pct),
    INDEX idx_ma_5 (ma_5),
    INDEX idx_ma_20 (ma_20),

    CONSTRAINT fk_price_stock FOREIGN KEY (stock_id)
        REFERENCES stocks(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='每日行情数据表';


-- ============================================================
-- 技术分析指标表
-- ============================================================
DROP TABLE IF EXISTS stock_indicators;
CREATE TABLE stock_indicators (
    id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY  COMMENT '主键',
    stock_id        BIGINT UNSIGNED NOT NULL                    COMMENT '关联 stocks.id',
    trade_date      DATE            NOT NULL                    COMMENT '交易日期',

    -- MACD
    macd_dif        DECIMAL(10,4)   DEFAULT NULL                COMMENT 'MACD DIF 快线',
    macd_dea        DECIMAL(10,4)   DEFAULT NULL                COMMENT 'MACD DEA 慢线',
    macd_bar        DECIMAL(10,4)   DEFAULT NULL                COMMENT 'MACD 柱状值 (2*(DIF-DEA))',

    -- KDJ
    kdj_k           DECIMAL(7,3)    DEFAULT NULL                COMMENT 'KDJ K 值',
    kdj_d           DECIMAL(7,3)    DEFAULT NULL                COMMENT 'KDJ D 值',
    kdj_j           DECIMAL(7,3)    DEFAULT NULL                COMMENT 'KDJ J 值',

    -- RSI
    rsi_6           DECIMAL(7,3)    DEFAULT NULL                COMMENT '6日 RSI',
    rsi_12          DECIMAL(7,3)    DEFAULT NULL                COMMENT '12日 RSI',
    rsi_24          DECIMAL(7,3)    DEFAULT NULL                COMMENT '24日 RSI',

    -- BOLL（布林带）
    boll_upper      DECIMAL(10,3)   DEFAULT NULL                COMMENT '布林上轨',
    boll_mid        DECIMAL(10,3)   DEFAULT NULL                COMMENT '布林中轨（20日均线）',
    boll_lower      DECIMAL(10,3)   DEFAULT NULL                COMMENT '布林下轨',

    -- WR（威廉指标）
    wr_10           DECIMAL(7,3)    DEFAULT NULL                COMMENT '10日威廉指标',
    wr_6            DECIMAL(7,3)    DEFAULT NULL                COMMENT '6日威廉指标',

    -- OBV（能量潮）
    obv             DECIMAL(16,2)   DEFAULT NULL                COMMENT 'OBV 累计值',

    -- ATR（平均真实波幅）
    atr_14          DECIMAL(10,3)   DEFAULT NULL                COMMENT '14日 ATR',

    created_at      DATETIME        DEFAULT CURRENT_TIMESTAMP   COMMENT '创建时间',

    UNIQUE KEY uk_stock_date_ind (stock_id, trade_date),
    INDEX idx_trade_date (trade_date),

    CONSTRAINT fk_indicator_stock FOREIGN KEY (stock_id)
        REFERENCES stocks(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='技术分析指标表';


-- ============================================================
-- 资金流向分析表
-- ============================================================
DROP TABLE IF EXISTS stock_money_flow;
CREATE TABLE stock_money_flow (
    id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY  COMMENT '主键',
    stock_id        BIGINT UNSIGNED NOT NULL                    COMMENT '关联 stocks.id',
    trade_date      DATE            NOT NULL                    COMMENT '交易日期',

    main_net_inflow DECIMAL(16,2)   DEFAULT 0.00                COMMENT '主力净流入（元）',
    main_inflow_pct DECIMAL(7,3)    DEFAULT NULL                COMMENT '主力流入占比（%）',

    super_large_net DECIMAL(16,2)   DEFAULT 0.00                COMMENT '超大单净流入',
    large_net       DECIMAL(16,2)   DEFAULT 0.00                COMMENT '大单净流入',
    medium_net      DECIMAL(16,2)   DEFAULT 0.00                COMMENT '中单净流入',
    small_net       DECIMAL(16,2)   DEFAULT 0.00                COMMENT '小单净流入',

    created_at      DATETIME        DEFAULT CURRENT_TIMESTAMP   COMMENT '创建时间',

    UNIQUE KEY uk_flow_stock_date (stock_id, trade_date),
    INDEX idx_trade_date (trade_date),
    INDEX idx_main_net (main_net_inflow),

    CONSTRAINT fk_flow_stock FOREIGN KEY (stock_id)
        REFERENCES stocks(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='资金流向分析表';


-- ============================================================
-- 分时数据表（可选，用于日内分析）
-- ============================================================
DROP TABLE IF EXISTS stock_intraday;
CREATE TABLE stock_intraday (
    id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY  COMMENT '主键',
    stock_id        BIGINT UNSIGNED NOT NULL                    COMMENT '关联 stocks.id',
    trade_date      DATE            NOT NULL                    COMMENT '交易日期',
    trade_time      TIME            NOT NULL                    COMMENT '交易时间',

    current_price   DECIMAL(10,2)   NOT NULL                    COMMENT '当前价格',
    volume          BIGINT UNSIGNED DEFAULT 0                   COMMENT '累计成交量',
    amount          DECIMAL(16,2)   DEFAULT 0.00                COMMENT '累计成交额',
    avg_price       DECIMAL(10,2)   DEFAULT NULL                COMMENT '均价',

    created_at      DATETIME        DEFAULT CURRENT_TIMESTAMP   COMMENT '创建时间',

    UNIQUE KEY uk_intra_stock_time (stock_id, trade_date, trade_time),
    INDEX idx_trade_date (trade_date),

    CONSTRAINT fk_intra_stock FOREIGN KEY (stock_id)
        REFERENCES stocks(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='分时数据表';


-- ============================================================
-- 示例数据
-- ============================================================

INSERT INTO stocks (stock_code, stock_name, exchange, market, industry, listing_date, total_shares, circulating_shares) VALUES
('600519', '贵州茅台', 'SH', '主板', '白酒', '2001-08-27', 1256197800, 1256197800),
('000858', '五粮液',   'SZ', '主板', '白酒', '1998-04-27', 3881608000, 3881608000),
('300750', '宁德时代', 'SZ', '创业板', '电池', '2018-06-11', 4398800000, 3893800000),
('688981', '中芯国际', 'SH', '科创板', '半导体', '2020-07-16', 7965490000, 7965490000);


INSERT INTO stock_daily_prices
    (stock_id, trade_date, open_price, high_price, low_price, close_price, pre_close_price,
     change_amount, change_pct, volume, amount, turnover_rate, amplitude, ma_5, ma_10, ma_20)
VALUES
    (1, '2026-06-24', 1680.00, 1705.50, 1675.00, 1700.00, 1678.00,
      22.00, 1.3114, 3500000, 5925000000.00, 0.2786, 1.82, 1695.00, 1690.00, 1685.00),
    (1, '2026-06-25', 1702.00, 1715.00, 1698.00, 1712.00, 1700.00,
      12.00, 0.7059, 3200000, 5462400000.00, 0.2547, 1.00, 1698.00, 1692.00, 1686.50),
    (1, '2026-06-26', 1710.00, 1725.00, 1705.00, 1685.00, 1712.00,
      -27.00, -1.5771, 4200000, 7187000000.00, 0.3343, 1.17, 1699.00, 1694.00, 1688.00),
    (1, '2026-06-29', 1682.00, 1695.00, 1670.00, 1690.00, 1685.00,
      5.00, 0.2967, 3800000, 6415000000.00, 0.3025, 1.48, 1695.00, 1695.00, 1689.00),
    (1, '2026-06-30', 1692.00, 1710.00, 1688.00, 1705.00, 1690.00,
      15.00, 0.8876, 3400000, 5785000000.00, 0.2706, 1.30, 1698.40, 1697.00, 1690.50);


INSERT INTO stock_indicators
    (stock_id, trade_date, macd_dif, macd_dea, macd_bar, kdj_k, kdj_d, kdj_j, rsi_6, rsi_12, rsi_24,
     boll_upper, boll_mid, boll_lower, wr_10, wr_6, obv, atr_14)
VALUES
    (1, '2026-06-30', 5.2345, 3.1256, 4.2178, 65.234, 58.912, 77.878, 55.234, 52.456, 50.123,
     1720.500, 1690.500, 1660.500, 35.500, 28.200, 12580000000.00, 15.230);


-- ============================================================
-- 常用分析查询（示例）
-- ============================================================

-- 1. 查询某股票近 5 日行情
/*
SELECT trade_date, open_price, high_price, low_price, close_price,
       change_pct, volume, turnover_rate, ma_5, ma_20
FROM stock_daily_prices
WHERE stock_id = 1
ORDER BY trade_date DESC
LIMIT 5;
*/

-- 2. 查找放量上涨的股票（当日涨幅>3% 且成交量>5日均量的1.5倍）
/*
SELECT s.stock_code, s.stock_name, p.close_price, p.change_pct, p.volume
FROM stock_daily_prices p
JOIN stocks s ON s.id = p.stock_id
WHERE p.trade_date = CURDATE()
  AND p.change_pct > 3
  AND p.volume > (
      SELECT AVG(volume)
      FROM stock_daily_prices p2
      WHERE p2.stock_id = p.stock_id
        AND p2.trade_date BETWEEN DATE_SUB(CURDATE(), INTERVAL 5 DAY) AND DATE_SUB(CURDATE(), INTERVAL 1 DAY)
  ) * 1.5;
*/

-- 3. 金叉信号查询（MA5 上穿 MA20，且前一日 MA5 <= MA20）
/*
SELECT s.stock_code, s.stock_name, today.trade_date,
       today.ma_5 AS today_ma5, today.ma_20 AS today_ma20,
       prev.ma_5 AS prev_ma5, prev.ma_20 AS prev_ma20
FROM stock_daily_prices today
JOIN stock_daily_prices prev ON prev.stock_id = today.stock_id
    AND prev.trade_date = DATE_SUB(today.trade_date, INTERVAL 1 DAY)
JOIN stocks s ON s.id = today.stock_id
WHERE today.ma_5 > today.ma_20
  AND prev.ma_5 <= prev.ma_20
  AND today.trade_date = CURDATE();
*/

-- 4. 综合筛选（MACD金叉 + RSI不超买 + 放量）
/*
SELECT s.stock_code, s.stock_name, p.trade_date,
       p.close_price, p.change_pct,
       i.macd_dif, i.macd_dea, i.rsi_6, p.turnover_rate
FROM stock_daily_prices p
JOIN stock_indicators i ON i.stock_id = p.stock_id AND i.trade_date = p.trade_date
JOIN stocks s ON s.id = p.stock_id
WHERE p.trade_date = CURDATE()
  AND i.macd_dif > i.macd_dea           -- MACD 金叉
  AND i.rsi_6 BETWEEN 30 AND 70         -- RSI 合理区间
  AND p.change_pct > 0                  -- 上涨
  AND p.turnover_rate > 1               -- 换手率 > 1%
ORDER BY p.change_pct DESC;
*/
