"""Constants and utilities related to analysts configuration."""

from src.agents import portfolio_manager
from src.agents.aswath_damodaran import aswath_damodaran_agent
from src.agents.ben_graham import ben_graham_agent
from src.agents.bill_ackman import bill_ackman_agent
from src.agents.cathie_wood import cathie_wood_agent
from src.agents.charlie_munger import charlie_munger_agent
from src.agents.fundamentals import fundamentals_analyst_agent
from src.agents.michael_burry import michael_burry_agent
from src.agents.phil_fisher import phil_fisher_agent
from src.agents.peter_lynch import peter_lynch_agent
from src.agents.sentiment import sentiment_analyst_agent
from src.agents.stanley_druckenmiller import stanley_druckenmiller_agent
from src.agents.technicals import technical_analyst_agent
from src.agents.valuation import valuation_analyst_agent
from src.agents.warren_buffett import warren_buffett_agent
from src.agents.rakesh_jhunjhunwala import rakesh_jhunjhunwala_agent
from src.agents.mohnish_pabrai import mohnish_pabrai_agent
from src.agents.nassim_taleb import nassim_taleb_agent
from src.agents.news_sentiment import news_sentiment_agent
from src.agents.growth_agent import growth_analyst_agent

# Define analyst configuration - single source of truth
ANALYST_CONFIG = {
    "aswath_damodaran": {
        "display_name": "Aswath Damodaran",
        "description": "估值大师",
        "investing_style": "专注于内在价值和财务指标，通过严谨的估值分析评估投资机会。",
        "agent_func": aswath_damodaran_agent,
        "type": "analyst",
        "order": 0,
    },
    "ben_graham": {
        "display_name": "Ben Graham",
        "description": "价值投资之父",
        "investing_style": "强调安全边际，通过系统化价值分析寻找基本面扎实且被低估的公司。",
        "agent_func": ben_graham_agent,
        "type": "analyst",
        "order": 1,
    },
    "bill_ackman": {
        "display_name": "Bill Ackman",
        "description": "激进投资者",
        "investing_style": "通过战略性施压管理层和逆向布局来释放公司价值。",
        "agent_func": bill_ackman_agent,
        "type": "analyst",
        "order": 2,
    },
    "cathie_wood": {
        "display_name": "Cathie Wood",
        "description": "成长投资代表",
        "investing_style": "关注颠覆式创新与成长性，投资于引领技术进步和行业变革的公司。",
        "agent_func": cathie_wood_agent,
        "type": "analyst",
        "order": 3,
    },
    "charlie_munger": {
        "display_name": "Charlie Munger",
        "description": "理性思考者",
        "investing_style": "坚持以理性决策做价值投资，重点关注高质量企业和长期复利增长。",
        "agent_func": charlie_munger_agent,
        "type": "analyst",
        "order": 4,
    },
    "michael_burry": {
        "display_name": "Michael Burry",
        "description": "逆向投资者",
        "investing_style": "擅长通过深度基本面研究做逆向布局，既会做空高估资产，也会买入被低估标的。",
        "agent_func": michael_burry_agent,
        "type": "analyst",
        "order": 5,
    },
    "mohnish_pabrai": {
        "display_name": "Mohnish Pabrai",
        "description": "低风险高赔率投资者",
        "investing_style": "通过基本面分析和安全边际寻找低风险、高回报的长期成长机会。",
        "agent_func": mohnish_pabrai_agent,
        "type": "analyst",
        "order": 6,
    },
    "nassim_taleb": {
        "display_name": "Nassim Taleb",
        "description": "黑天鹅风险分析师",
        "investing_style": "关注尾部风险、反脆弱性和非对称收益，偏好下行有限、上行开放的凸性机会。",
        "agent_func": nassim_taleb_agent,
        "type": "analyst",
        "order": 7,
    },
    "peter_lynch": {
        "display_name": "Peter Lynch",
        "description": "十倍股猎手",
        "investing_style": "偏好业务模式易懂且增长潜力强的公司，践行“买你所懂”的策略。",
        "agent_func": peter_lynch_agent,
        "type": "analyst",
        "order": 8,
    },
    "phil_fisher": {
        "display_name": "Phil Fisher",
        "description": "草根调研派",
        "investing_style": "重视优秀管理层和创新产品，通过深入调研寻找长期成长公司。",
        "agent_func": phil_fisher_agent,
        "type": "analyst",
        "order": 9,
    },
    "rakesh_jhunjhunwala": {
        "display_name": "Rakesh Jhunjhunwala",
        "description": "印度大牛",
        "investing_style": "结合宏观洞察投资高成长行业，尤其关注新兴市场和本土机会。",
        "agent_func": rakesh_jhunjhunwala_agent,
        "type": "analyst",
        "order": 10,
    },
    "stanley_druckenmiller": {
        "display_name": "Stanley Druckenmiller",
        "description": "宏观投资者",
        "investing_style": "通过自上而下的宏观分析把握货币、商品、利率和成长趋势中的大机会。",
        "agent_func": stanley_druckenmiller_agent,
        "type": "analyst",
        "order": 11,
    },
    "warren_buffett": {
        "display_name": "Warren Buffett",
        "description": "奥马哈先知",
        "investing_style": "通过价值投资和长期持有，寻找基本面优秀且具备竞争优势的公司。",
        "agent_func": warren_buffett_agent,
        "type": "analyst",
        "order": 12,
    },
    "technical_analyst": {
        "display_name": "Technical Analyst",
        "description": "技术图表分析师",
        "investing_style": "关注图表形态和市场趋势，结合技术指标与价格行为做出判断。",
        "agent_func": technical_analyst_agent,
        "type": "analyst",
        "order": 13,
    },
    "fundamentals_analyst": {
        "display_name": "Fundamentals Analyst",
        "description": "基本面分析师",
        "investing_style": "深入分析财报和经济指标，从基本面角度评估公司的内在价值。",
        "agent_func": fundamentals_analyst_agent,
        "type": "analyst",
        "order": 14,
    },
    "growth_analyst": {
        "display_name": "Growth Analyst",
        "description": "成长分析师",
        "investing_style": "结合增长趋势和估值水平，寻找具备持续成长潜力的机会。",
        "agent_func": growth_analyst_agent,
        "type": "analyst",
        "order": 15,
    },
    "news_sentiment_analyst": {
        "display_name": "News Sentiment Analyst",
        "description": "新闻情绪分析师",
        "investing_style": "通过新闻情绪与事件解读判断市场方向并识别交易机会。",
        "agent_func": news_sentiment_agent,
        "type": "analyst",
        "order": 16,
    },
    "sentiment_analyst": {
        "display_name": "Sentiment Analyst",
        "description": "市场情绪分析师",
        "investing_style": "通过市场情绪和投资者行为分析来预测市场变化并寻找机会。",
        "agent_func": sentiment_analyst_agent,
        "type": "analyst",
        "order": 17,
    },
    "valuation_analyst": {
        "display_name": "Valuation Analyst",
        "description": "估值分析师",
        "investing_style": "专注于评估公司的合理价值，结合多种估值模型和财务指标辅助决策。",
        "agent_func": valuation_analyst_agent,
        "type": "analyst",
        "order": 18,
    },
}

# Derive ANALYST_ORDER from ANALYST_CONFIG for backwards compatibility
ANALYST_ORDER = [(config["display_name"], key) for key, config in sorted(ANALYST_CONFIG.items(), key=lambda x: x[1]["order"])]


def get_analyst_nodes():
    """Get the mapping of analyst keys to their (node_name, agent_func) tuples."""
    return {key: (f"{key}_agent", config["agent_func"]) for key, config in ANALYST_CONFIG.items()}


def get_agents_list():
    """Get the list of agents for API responses."""
    return [
        {
            "key": key,
            "display_name": config["display_name"],
            "description": config["description"],
            "investing_style": config["investing_style"],
            "order": config["order"]
        }
        for key, config in sorted(ANALYST_CONFIG.items(), key=lambda x: x[1]["order"])
    ]
