DEFAULT_VENDOR_ORDER = {
    "cn": {
        "prices": ["cn_tushare", "cn_akshare", "cn_baostock", "financial_datasets"],
        "financial_metrics": ["cn_akshare", "financial_datasets"],
        "news": ["cn_akshare", "financial_datasets"],
        "insider_trades": ["cn_akshare", "financial_datasets"],
        "realtime_quotes": ["cn_tushare", "cn_akshare"],
        "search": ["cn_tushare", "cn_akshare"],
    },
    "default": {
        "prices": ["financial_datasets"],
        "financial_metrics": ["financial_datasets"],
        "news": ["financial_datasets"],
        "insider_trades": ["financial_datasets"],
        "realtime_quotes": [],
        "search": [],
    },
}
