#!/usr/bin/env python3
"""日本株トレーディングツール

Usage:
    python trade_tool.py analyze 7203
    python trade_tool.py entry 7203 --strategy auto
    python trade_tool.py stoploss 7203 --entry-price 2900 --direction long
    python trade_tool.py position size --equity 1000000 --entry-price 2900 --stop-price 2800
    python trade_tool.py position add --symbol 7203.T --direction long --entry-price 2900 --shares 100 --stop-price 2800
    python trade_tool.py position list
    python trade_tool.py position close 1 --exit-price 3000 --reason "目標達成"
    python trade_tool.py review
"""

from trading.cli import main

if __name__ == "__main__":
    main()
