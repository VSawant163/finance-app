from flask import Blueprint, render_template, request, jsonify
import random
import math

simulator = Blueprint("simulator", __name__)

# ==================================================
# MOCK STOCK DATABASE (learning only)
# ==================================================
MOCK_STOCKS = {
    "TCS": {"price": 3500, "mu": 0.12, "vol": 0.18},
    "INFY": {"price": 1500, "mu": 0.14, "vol": 0.22},
    "RELIANCE": {"price": 2600, "mu": 0.11, "vol": 0.20},
    "HDFC": {"price": 1700, "mu": 0.10, "vol": 0.16},
}


# ==================================================
# SIMULATOR PAGE
# ==================================================
@simulator.route("/simulator")
def simulator_page():
    return render_template(
        "simulator.html",
        stocks=list(MOCK_STOCKS.keys())
    )


# ==================================================
# MAIN SIMULATION API
# ==================================================
@simulator.route("/simulator/simulate", methods=["POST"])
def simulate():
    data = request.get_json() or {}
    mode = data.get("mode", "sip")  # sip | stock

    if mode == "sip":
        return simulate_sip(data)
    elif mode == "stock":
        return simulate_stock(data)
    else:
        return jsonify({"error": "Invalid mode"}), 400


# ==================================================
# SIP MODE (Monthly investing)
# ==================================================
def simulate_sip(data):
    try:
        S0 = float(data.get("initial_price", 100))
        months = int(data.get("months", 12))
        annual_return = float(data.get("annual_return", 12)) / 100
        annual_vol = float(data.get("annual_volatility", 20)) / 100
        monthly_investment = float(data.get("monthly_investment", 1000))
        lump_sum = float(data.get("lump_sum", 0))
    except:
        return jsonify({"error": "Invalid SIP inputs"}), 400

    # Convert annual → monthly
    mu = (1 + annual_return) ** (1 / 12) - 1
    sigma = annual_vol / math.sqrt(12)

    price = S0
    shares = 0.0
    total_invested = 0.0

    prices = [round(price, 2)]
    portfolio = [0]
    months_list = [0]

    # Lump sum at start
    if lump_sum > 0:
        shares += lump_sum / price
        total_invested += lump_sum

    for m in range(1, months + 1):
        r = random.gauss(mu, sigma)
        price *= (1 + r)

        shares += monthly_investment / price
        total_invested += monthly_investment

        prices.append(round(price, 2))
        portfolio.append(round(shares * price, 2))
        months_list.append(m)

    final_value = portfolio[-1]
    profit = final_value - total_invested
    years = months / 12
    cagr = (final_value / total_invested) ** (1 / years) - 1 if years > 0 else None

    return jsonify({
        "mode": "sip",
        "months": months_list,
        "prices": prices,
        "portfolio": portfolio,
        "total_invested": round(total_invested, 2),
        "final_value": round(final_value, 2),
        "profit": round(profit, 2),
        "cagr": round(cagr, 4) if cagr else None
    })


# ==================================================
# STOCK MODE (Monthly Buy & Hold)
# ==================================================
def simulate_stock(data):
    try:
        stock_name = data.get("stock")
        months = int(data.get("months", 12))
        investment = float(data.get("investment", 10000))
    except:
        return jsonify({"error": "Invalid stock inputs"}), 400

    if stock_name not in MOCK_STOCKS:
        return jsonify({"error": "Unknown stock"}), 400

    stock = MOCK_STOCKS[stock_name]
    price = stock["price"]
    annual_return = stock["mu"]
    annual_vol = stock["vol"]

    mu = (1 + annual_return) ** (1 / 12) - 1
    sigma = annual_vol / math.sqrt(12)

    shares = investment / price

    prices = [round(price, 2)]
    portfolio = [round(investment, 2)]
    months_list = [0]

    for m in range(1, months + 1):
        r = random.gauss(mu, sigma)
        price *= (1 + r)

        prices.append(round(price, 2))
        portfolio.append(round(shares * price, 2))
        months_list.append(m)

    final_value = portfolio[-1]
    profit = final_value - investment
    years = months / 12
    cagr = (final_value / investment) ** (1 / years) - 1 if years > 0 else None

    return jsonify({
        "mode": "stock",
        "stock": stock_name,
        "months": months_list,
        "prices": prices,
        "portfolio": portfolio,
        "total_invested": round(investment, 2),
        "final_value": round(final_value, 2),
        "profit": round(profit, 2),
        "cagr": round(cagr, 4) if cagr else None
    })
