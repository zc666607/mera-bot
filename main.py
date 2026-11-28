import time
import requests

print("Captain Ka Bot ON Ho Gaya!")

while True:
    try:
        link = "https://fapi.binance.com/fapi/v1/premiumIndex?symbol=BTCUSDT"
        data = requests.get(link).json()
        funding = float(data['lastFundingRate'])
        print("Funding Rate:", funding)

        if funding > 0.0002:
            print("SIGNAL: SHORT Socho!")
        elif funding < -0.0002:
            print("SIGNAL: LONG Socho!")
        else:
            print("SIGNAL: NO TRADE!")

    except Exception as e:
        print("Error:", e)

    print("1 Ghanta So Raha Hu...")
    time.sleep(3600)
