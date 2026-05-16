# Stock Market Trading Automation

An automated trading bot system for stock market trading using Angel One API.

## Features

- **Multiple Trading Strategies**: Various bot implementations with different trading approaches
- **Live Market Data**: Real-time market data integration
- **Balance-Aware Trading**: Intelligent position sizing based on available balance
- **Multi-Asset Support**: Trade across multiple assets simultaneously
- **Comprehensive Logging**: Detailed logging for monitoring and debugging

## Project Structure

```
├── src/
│   ├── bots/                    # Trading bot implementations
│   │   ├── trading_bot_complete.py
│   │   ├── balance_aware_bot.py
│   │   ├── advanced_multi_asset_bot.py
│   │   ├── live_data_bot.py
│   │   ├── ultimate_live_trading_bot.py
│   │   └── expanded_universe_bot.py
│   └── utils/                   # Utility scripts
│       └── verify_real_login.py
├── config/                      # Configuration files
├── logs/                        # Log files
├── docs/                        # Documentation
└── tests/                       # Test files
```

## Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/techypraveen12081994-perfdesign/Stock_Market-Automation.git
   cd Stock_Market-Automation
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   
   Create a `.env` file in the `config/` directory:
   ```
   ANGEL_API_KEY=your_api_key
   ANGEL_CLIENT_ID=your_client_id
   ANGEL_PIN=your_pin
   ANGEL_TOTP_SECRET=your_totp_secret
   ```

## Usage

### Verify Login
```bash
python src/utils/verify_real_login.py
```

### Run Trading Bots

Choose from various bot implementations:

```bash
# Complete trading bot
python src/bots/trading_bot_complete.py

# Balance-aware bot
python src/bots/balance_aware_bot.py

# Live data bot
python src/bots/live_data_bot.py

# Ultimate live trading bot
python src/bots/ultimate_live_trading_bot.py
```

## Trading Bots

### 1. Trading Bot Complete
Basic complete trading bot with essential features.

### 2. Balance Aware Bot
Intelligent position sizing based on available account balance.

### 3. Advanced Multi-Asset Bot
Trade multiple assets simultaneously with advanced strategies.

### 4. Live Data Bot
Real-time market data integration for live trading decisions.

### 5. Ultimate Live Trading Bot
Comprehensive bot with all features combined.

## Safety & Risk Management

- **Paper Trading**: Test strategies before going live
- **Position Sizing**: Automatic calculation based on risk parameters
- **Stop Loss**: Built-in stop loss mechanisms
- **Risk Limits**: Configurable risk limits per trade

## Logging

All trading activities are logged in the `logs/` directory for monitoring and analysis.

## Security

- **Never commit `.env` files** containing API credentials
- Store sensitive information securely
- Use environment variables for configuration
- Review code before running in live trading mode

## Disclaimer

⚠️ **Trading stocks involves substantial risk of loss. This software is for educational purposes only. Always test thoroughly in a paper trading environment before using real money. The authors are not responsible for any financial losses incurred while using this software.**

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License.

## Support

For issues and questions, please open an issue on GitHub.
