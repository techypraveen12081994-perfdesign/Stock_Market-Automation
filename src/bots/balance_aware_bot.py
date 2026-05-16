
#!/usr/bin/env python3
"""
Balance-Aware Multi-Asset Bot
Checks REAL trading balance before placing any orders
"""
import os
import sys
import json
import requests
import pyotp
import random

class BalanceAwareBot:
    def __init__(self):
        self.load_credentials()
        self.auth_token = None
        self.real_balance = 0
        self.available_cash = 0
        self.trades = []
        
    def load_credentials(self):
        try:
            with open('.env', 'r') as f:
                for line in f:
                    if '=' in line and not line.startswith('#'):
                        key, value = line.strip().split('=', 1)
                        setattr(self, key.lower(), value)
        except FileNotFoundError:
            print("❌ .env file not found!")
            sys.exit(1)
    
    def generate_totp(self):
        totp = pyotp.TOTP(self.angel_totp_secret)
        return totp.now()
    
    def login_angelone(self):
        print("🔐 Balance-Aware Bot Login...")
        
        if self.angel_pin == "your_4_digit_pin_here":
            print("❌ Update PIN!")
            return False
        
        totp_code = self.generate_totp()
        print(f"   🔑 TOTP: {totp_code}")
        
        login_data = {
            "clientcode": self.angel_client_id,
            "password": self.angel_pin,
            "totp": totp_code
        }
        
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'X-UserType': 'USER',
            'X-SourceID': 'WEB',
            'X-ClientLocalIP': '130.41.60.72',
            'X-ClientPublicIP': '130.41.60.72', 
            'X-MACAddress': '00:00:00:00:00:00',
            'X-PrivateKey': self.angel_api_key
        }
        
        try:
            response = requests.post(
                "https://apiconnect.angelbroking.com/rest/auth/angelbroking/user/v1/loginByPassword",
                data=json.dumps(login_data), 
                headers=headers,
                timeout=15
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get('status'):
                    self.auth_token = result['data']['jwtToken']
                    print(f"   ✅ SUCCESS! {result['data'].get('clientname', 'Trader')}")
                    return True
            
            return False
        except Exception as e:
            print(f"   ❌ Error: {str(e)}")
            return False
    
    def get_real_balance(self):
        """Fetch REAL trading balance from AngelOne"""
        print("\n💰 Fetching REAL Account Balance...")
        
        try:
            headers = {
                'Authorization': f'Bearer {self.auth_token}',
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'X-UserType': 'USER',
                'X-SourceID': 'WEB',
                'X-ClientLocalIP': '130.41.60.72',
                'X-ClientPublicIP': '130.41.60.72',
                'X-MACAddress': '00:00:00:00:00:00',
                'X-PrivateKey': self.angel_api_key
            }
            
            url = "https://apiconnect.angelbroking.com/rest/secure/angelbroking/user/v1/getRMS"
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                if result.get('status'):
                    balance_data = result.get('data', {})
                    
                    self.available_cash = float(balance_data.get('availablecash', 0))
                    self.real_balance = float(balance_data.get('net', 0))
                    
                    print("   ✅ REAL BALANCE FETCHED:")
                    print(f"   💵 Available Cash: ₹{self.available_cash:,.2f}")
                    print(f"   💰 Total Balance: ₹{self.real_balance:,.2f}")
                    
                    return True
                else:
                    print(f"   ❌ Balance fetch failed: {result.get('message')}")
                    return False
            else:
                print(f"   ❌ HTTP Error: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"   ❌ Balance check error: {str(e)}")
            return False
    
    def calculate_safe_position_size(self, price, asset_type):
        """Calculate position size based on REAL available balance"""
        
        # Use actual available cash, not hardcoded amount
        if self.available_cash <= 0:
            print(f"   ❌ No available cash for trading!")
            return None
        
        # Conservative approach - use only 10% of available cash per trade
        max_position_value = self.available_cash * 0.1
        
        if asset_type == 'STOCK':
            # Stock: Direct purchase
            max_quantity = int(max_position_value / price)
            risk_per_trade = min(2000, self.available_cash * 0.02)  # 2% or ₹2000, whichever is less
            
            stop_distance = price * 0.0075  # 0.75% stop
            safe_quantity = int(risk_per_trade / stop_distance)
            
            final_quantity = min(max_quantity, safe_quantity)
            
        elif asset_type == 'FUTURE':
            # Futures: Check margin requirements
            margin_required = {
                'NIFTY': 150000,
                'BANKNIFTY': 180000,
                'FINNIFTY': 120000
            }
            
            required_margin = margin_required.get('NIFTY', 150000)  # Default NIFTY
            
            if self.available_cash < required_margin:
                print(f"   ❌ Insufficient margin for futures: Need ₹{required_margin:,}, Have ₹{self.available_cash:,}")
                return None
            
            lot_sizes = {'NIFTY': 50, 'BANKNIFTY': 15, 'FINNIFTY': 25}
            final_quantity = lot_sizes.get('NIFTY', 50)
            
        else:  # OPTIONS
            # Options: Premium based
            lot_sizes = {'NIFTY_CE': 50, 'BANKNIFTY_CE': 15}
            lot_size = lot_sizes.get('NIFTY_CE', 50)
            
            premium_cost = price * lot_size
            
            if self.available_cash < premium_cost:
                print(f"   ❌ Insufficient funds for options: Need ₹{premium_cost:,}, Have ₹{self.available_cash:,}")
                return None
            
            final_quantity = lot_size
        
        return {
            'quantity': final_quantity,
            'position_value': final_quantity * price,
            'available_cash': self.available_cash,
            'margin_used': (final_quantity * price / self.available_cash) * 100
        }
    
    def can_afford_trade(self, analysis):
        """Check if we can afford the trade with real balance"""
        position = self.calculate_safe_position_size(analysis['price'], analysis['asset_type'])
        
        if not position:
            return False, "Insufficient funds"
        
        if position['margin_used'] > 50:  # Don't use more than 50% of available cash
            return False, f"High margin usage: {position['margin_used']:.1f}%"
        
        return True, position
    
    def execute_balance_aware_trade(self, analysis):
        """Execute trade only if sufficient balance"""
        if analysis['confidence'] < 0.8:
            print(f"   ⚠️ {analysis['symbol']}: {analysis['confidence']:.1%} < 80% - SKIP")
            return False
        
        # CRITICAL: Check real balance before trading
        can_afford, result = self.can_afford_trade(analysis)
        
        if not can_afford:
            print(f"   ❌ {analysis['symbol']}: {result}")
            return False
        
        position = result
        
        print(f"   ✅ 💰 BALANCE CHECK PASSED")
        print(f"      Available: ₹{self.available_cash:,.2f}")
        print(f"      Required: ₹{position['position_value']:,.2f}")
        print(f"      Margin Usage: {position['margin_used']:.1f}%")
        
        # Calculate stops/targets
        price = analysis['price']
        
        if analysis['asset_type'] == 'STOCK':
            stop_loss = price * 0.9925 if analysis['signal'] == 'BUY' else price * 1.0075
            target = price * 1.03 if analysis['signal'] == 'BUY' else price * 0.97
        elif analysis['asset_type'] == 'FUTURE':
            stop_loss = price * 0.995 if analysis['signal'] == 'BUY' else price * 1.005
            target = price * 1.02 if analysis['signal'] == 'BUY' else price * 0.98
        else:  # OPTION
            stop_loss = price * 0.7 if analysis['signal'] == 'BUY' else price * 1.3
            target = price * 2.0 if analysis['signal'] == 'BUY' else price * 0.5
        
        trade = {
            'symbol': analysis['symbol'],
            'asset_type': analysis['asset_type'],
            'signal': analysis['signal'],
            'price': price,
            'quantity': position['quantity'],
            'stop_loss': stop_loss,
            'target': target,
            'position_value': position['position_value'],
            'margin_used': position['margin_used']
        }
        
        self.trades.append(trade)
        
        icons = {'STOCK': '📊', 'FUTURE': '⚡', 'OPTION': '🚀'}
        icon = icons.get(analysis['asset_type'], '📊')
        
        print(f"   ✅ {icon} {analysis['symbol']} {analysis['signal']}")
        print(f"      💰 Qty: {position['quantity']} @ ₹{price:,.2f}")
        print(f"      💵 Value: ₹{position['position_value']:,.2f}")
        print(f"      📊 Margin: {position['margin_used']:.1f}% of available cash")
        
        return True
    
    def run_balance_aware_session(self):
        """Run session with real balance checks"""
        print("🚀 BALANCE-AWARE MULTI-ASSET TRADING BOT")
        print("=" * 60)
        print("✅ Checks REAL balance before every trade")
        print()
        
        if not self.login_angelone():
            return
        
        # CRITICAL: Get real balance first
        if not self.get_real_balance():
            print("❌ Cannot proceed without balance information")
            return
        
        print(f"\n🎯 Trading with REAL balance: ₹{self.available_cash:,.2f}")
        print(f"🛡️ Conservative approach: Max 10% per position")
        print(f"📊 Balance-aware position sizing active")
        
        # Demo analysis with real balance checks
        print(f"\n🔍 ANALYZING WITH BALANCE AWARENESS:")
        print("-" * 45)
        
        # Simulate a few opportunities
        opportunities = [
            {'symbol': 'RELIANCE', 'asset_type': 'STOCK', 'price': 2450, 'signal': 'BUY', 'confidence': 0.87},
            {'symbol': 'NIFTY', 'asset_type': 'FUTURE', 'price': 22500, 'signal': 'BUY', 'confidence': 0.82},
            {'symbol': 'NIFTY_CE', 'asset_type': 'OPTION', 'price': 250, 'signal': 'BUY', 'confidence': 0.91}
        ]
        
        for opportunity in opportunities:
            print(f"\n🔥 OPPORTUNITY: {opportunity['asset_type']} - {opportunity['symbol']}")
            self.execute_balance_aware_trade(opportunity)
        
        print(f"\n" + "=" * 60)
        print(f"📊 BALANCE-AWARE SESSION COMPLETE")
        print(f"✅ All trades verified against real account balance!")

if __name__ == "__main__":
    bot = BalanceAwareBot()
    bot.run_balance_aware_session()

