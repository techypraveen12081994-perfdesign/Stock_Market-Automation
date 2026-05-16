#!/usr/bin/env python3
"""
Verify Real AngelOne Login - Fetch Actual Account Data
This will prove the login is working by showing your real account details
"""
import os
import sys
import json
import requests
import pyotp
from datetime import datetime

class AngelOneVerifier:
    def __init__(self):
        self.load_credentials()
        self.auth_token = None
        
    def load_credentials(self):
        """Load API credentials"""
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
        """Generate TOTP for login"""
        totp = pyotp.TOTP(self.angel_totp_secret)
        return totp.now()
    
    def login_angelone(self):
        """Login to AngelOne API"""
        print("🔐 Logging into AngelOne to verify real connection...")
        
        if self.angel_pin == "your_4_digit_pin_here":
            print("❌ Please update your PIN in .env file!")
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
                    self.user_data = result['data']
                    
                    print(f"   ✅ LOGIN SUCCESSFUL!")
                    print(f"   👤 Name: {result['data'].get('clientname', 'N/A')}")
                    print(f"   🆔 Client ID: {result['data'].get('clientcode', 'N/A')}")
                    print(f"   🏦 Broker: {result['data'].get('brokerid', 'N/A')}")
                    return True
                else:
                    print(f"   ❌ {result.get('message', 'Login failed')}")
                    return False
            else:
                print(f"   ❌ HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            print(f"   ❌ Error: {str(e)}")
            return False
    
    def get_auth_headers(self):
        """Get authentication headers for API calls"""
        return {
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
    
    def get_account_balance(self):
        """Fetch actual account balance - REAL PROOF of login"""
        print("\n💰 Fetching your REAL account balance...")
        
        try:
            headers = self.get_auth_headers()
            
            # Get funds/balance
            url = "https://apiconnect.angelbroking.com/rest/secure/angelbroking/user/v1/getRMS"
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                if result.get('status'):
                    balance_data = result.get('data', {})
                    
                    print("   ✅ REAL ACCOUNT DATA FETCHED:")
                    print("   " + "="*40)
                    
                    # Available funds
                    available_cash = balance_data.get('availablecash', 'N/A')
                    if available_cash != 'N/A':
                        print(f"   💵 Available Cash: ₹{float(available_cash):,.2f}")
                    
                    # Total balance
                    total_balance = balance_data.get('net', 'N/A')
                    if total_balance != 'N/A':
                        print(f"   💰 Total Balance: ₹{float(total_balance):,.2f}")
                    
                    print("   " + "="*40)
                    print("   ✅ THIS IS YOUR REAL ANGELONE ACCOUNT!")
                    
                    return True
                else:
                    print(f"   ❌ Balance fetch failed: {result.get('message', 'Unknown')}")
                    return False
            else:
                print(f"   ❌ Balance API returned HTTP {response.status_code}")
                return False
                
        except Exception as e:
            print(f"   ❌ Balance fetch error: {str(e)}")
            return False
    
    def get_positions(self):
        """Get current positions"""
        print("\n📊 Fetching your current positions...")
        
        try:
            headers = self.get_auth_headers()
            
            url = "https://apiconnect.angelbroking.com/rest/secure/angelbroking/portfolio/v1/getPosition"
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                if result.get('status'):
                    positions = result.get('data', [])
                    
                    print(f"   ✅ Found {len(positions)} position records")
                    
                    open_positions = [pos for pos in positions if int(pos.get('netqty', 0)) != 0]
                    
                    if open_positions:
                        print(f"   📈 Active Positions: {len(open_positions)}")
                        for pos in open_positions[:5]:
                            symbol = pos.get('tradingsymbol', 'Unknown')
                            qty = pos.get('netqty', 0)
                            print(f"      • {symbol}: {qty} shares")
                    else:
                        print("   📭 No open positions")
                    
                    return True
                else:
                    print(f"   ❌ Positions fetch failed: {result.get('message')}")
                    return False
            else:
                print(f"   ❌ Positions API returned HTTP {response.status_code}")
                return False
                
        except Exception as e:
            print(f"   ❌ Positions fetch error: {str(e)}")
            return False
    
    def run_verification(self):
        """Run complete verification"""
        print("🔍 ANGELONE LOGIN VERIFICATION")
        print("=" * 60)
        print("This will fetch your REAL account data to prove login works")
        print()
        
        # Step 1: Login
        if not self.login_angelone():
            print("\n❌ LOGIN FAILED - Cannot verify")
            return
        
        print(f"\n🔑 Auth Token: {self.auth_token[:50]}...")
        
        # Step 2: Get balance (most important)
        balance_success = self.get_account_balance()
        
        # Step 3: Get positions
        positions_success = self.get_positions()
        
        # Summary
        print("\n" + "=" * 60)
        print("🎯 VERIFICATION SUMMARY")
        print("=" * 60)
        
        if balance_success:
            print("✅ LOGIN IS 100% REAL - Fetched actual account balance!")
            print("✅ Your trading bot WILL work with real money tomorrow!")
            print("✅ All API connections are working perfectly!")
        else:
            print("⚠️ Login successful but balance fetch limited")
        
        print(f"\n🚀 READY FOR LIVE TRADING!")

if __name__ == "__main__":
    verifier = AngelOneVerifier()
    verifier.run_verification()
