import os
import sys
# DON\'T CHANGE THIS !!!
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, send_from_directory, jsonify
from flask_cors import CORS
import stripe
import requests
from datetime import datetime, timedelta
import logging

app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), \'static\'))
app.config[\'SECRET_KEY\'] = \'asdf#FGSgvasgf$5$WGT\'

# Enable CORS for all routes
CORS(app)

# Set up Stripe API key
stripe.api_key = os.environ.get("STRIPE_API_KEY")

# Aryeo API configuration
ARYEO_API_KEY = os.environ.get("ARYEO_API_KEY")
ARYEO_BASE_URL = "https://api.aryeo.com/v1"

def get_aryeo_headers():
    """Get headers for Aryeo API requests"""
    return {
        \'Authorization\': f\'Bearer {ARYEO_API_KEY}\',
        \'Content-Type\': \'application/json\',
        \'Accept\': \'application/json\'
    }

# Stripe routes
@app.route(\'/api/stripe/health\', methods=[\'GET\'])
def stripe_health_check():
    """Health check endpoint for Stripe API"""
    try:
        # Test Stripe connection by fetching account info
        account = stripe.Account.retrieve()
        return jsonify({
            \'status\': \'healthy\',
            \'stripe_connected\': True,
            \'account_id\': account.id
        })
    except Exception as e:
        return jsonify({
            \'status\': \'error\',
            \'stripe_connected\': False,
            \'error\': str(e)
        }), 500

@app.route(\'/api/stripe/dashboard-data\', methods=[\'GET\'])
def get_stripe_dashboard_data():
    """Get comprehensive dashboard data from Stripe API"""
    try:
        print("Fetching Stripe dashboard data...")
        
        # Calculate date range (last 30 days)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        start_timestamp = int(start_date.timestamp())
        end_timestamp = int(end_date.timestamp())
        
        # Fetch charges (transactions)
        charges = stripe.Charge.list(
            limit=100,
            created={
                \'gte\': start_timestamp,
                \'lte\': end_timestamp
            }
        )
        
        # Fetch customers
        customers = stripe.Customer.list(
            limit=100,
            created={
                \'gte\': start_timestamp,
                \'lte\': end_timestamp
            }
        )
        
        # Process charges data
        total_revenue = sum(charge.amount for charge in charges.data if charge.status == \'succeeded\') / 100
        successful_charges = [charge for charge in charges.data if charge.status == \'succeeded\']
        total_transactions = len(charges.data)
        success_rate = (len(successful_charges) / total_transactions * 100) if total_transactions > 0 else 0
        avg_order_value = total_revenue / len(successful_charges) if successful_charges else 0
        
        # Create revenue trend data (daily)
        revenue_by_day = {}
        for charge in successful_charges:
            charge_date = datetime.fromtimestamp(charge.created).strftime(\'%Y-%m-%d\')
            revenue_by_day[charge_date] = revenue_by_day.get(charge_date, 0) + (charge.amount / 100)
        
        revenue_trend = [{\'date\': date, \'revenue\': revenue} for date, revenue in sorted(revenue_by_day.items())]
        
        # Create customer analytics
        customers_by_day = {}
        for customer in customers.data:
            customer_date = datetime.fromtimestamp(customer.created).strftime(\'%Y-%m-%d\')
            customers_by_day[customer_date] = customers_by_day.get(customer_date, 0) + 1
        
        customer_analytics = [{\'date\': date, \'new_customers\': count} for date, count in sorted(customers_by_day.items())]
        
        # Recent transactions
        recent_transactions = []
        for charge in charges.data[:10]:
            recent_transactions.append({
                \'id\': charge.id,
                \'amount\': charge.amount / 100,
                \'currency\': charge.currency.upper(),
                \'status\': charge.status,
                \'created\': datetime.fromtimestamp(charge.created).strftime(\'%Y-%m-%d %H:%M\'),
                \'customer_email\': charge.billing_details.email if charge.billing_details and charge.billing_details.email else \'No email\',
                \'description\': charge.description or \'No description\'
            })
        
        # Payment methods analysis
        payment_methods = {}
        for charge in successful_charges:
            if charge.payment_method_details:
                method_type = charge.payment_method_details.type
                if method_type == \'card\':
                    method_name = \'Card\'
                elif method_type == \'bank_transfer\':
                    method_name = \'Bank Transfer\'
                else:
                    method_name = \'Digital Wallet\'
                payment_methods[method_name] = payment_methods.get(method_name, 0) + 1
        
        payment_method_data = [{\'method\': method, \'count\': count} for method, count in payment_methods.items()]
        
        dashboard_data = {
            \'overview\': {
                \'total_revenue\': total_revenue,
                \'new_customers\': len(customers.data),
                \'success_rate\': round(success_rate, 1),
                \'avg_order_value\': round(avg_order_value, 2),
                \'total_transactions\': total_transactions
            },
            \'revenue_trend\': revenue_trend,
            \'customer_analytics\': customer_analytics,
            \'recent_transactions\': recent_transactions,
            \'payment_methods\': payment_method_data
        }
        
        print("Fetching Stripe dashboard data...")
        return jsonify(dashboard_data)
        
    except Exception as e:
        print(f"Error fetching Stripe dashboard data: {str(e)}")
        return jsonify({\'error\': \'Internal server error\', \'message\': str(e)}), 500

# Aryeo routes
@app.route(\'/api/aryeo/health\', methods=[\'GET\'])
def aryeo_health_check():
    """Health check endpoint for Aryeo API"""
    try:
        # Test Aryeo connection by fetching a small amount of data
        response = requests.get(
            f"{ARYEO_BASE_URL}/listings",
            headers=get_aryeo_headers(),
            params={\'per_page\': 1},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            return jsonify({
                \'status\': \'healthy\',
                \'aryeo_connected\': True,
                \'api_response\': \'success\'
            })
        else:
            return jsonify({
                \'status\': \'error\',
                \'aryeo_connected\': False,
                \'error\': f\'API returned status {response.status_code}\'
            }), 500
            
    except Exception as e:
        return jsonify({
            \'status\': \'error\',
            \'aryeo_connected\': False,
            \'error\': str(e)
        }), 500

@app.route(\'/api/aryeo/dashboard-data\', methods=[\'GET\'])
def get_aryeo_dashboard_data():
    """Get comprehensive dashboard data from Aryeo API"""
    try:
        print("Fetching Aryeo dashboard data...")
        
        # Fetch listings
        listings_response = requests.get(
            f"{ARYEO_BASE_URL}/listings",
            headers=get_aryeo_headers(),
            params={
                \'include\': \'list_agent\',
                \'per_page\': 100,
                \'sort\': \'-created_at\'
            },
            timeout=30
        )
        
        # Fetch orders
        orders_response = requests.get(
            f"{ARYEO_BASE_URL}/orders",
            headers=get_aryeo_headers(),
            params={
                \'include\': \'items,customer\',
                \'per_page\': 100,
                \'sort\': \'-created_at\'
            },
            timeout=30
        )
        
        if listings_response.status_code != 200:
            raise Exception(f"Listings API error: {listings_response.status_code}")
        
        if orders_response.status_code != 200:
            raise Exception(f"Orders API error: {orders_response.status_code}")
        
        listings_data = listings_response.json().get(\'data\', [])
        orders_data = orders_response.json().get(\'data\', [])
        
        print(f"Processing {len(listings_data)} listings and {len(orders_data)} orders")
        
        # Process listings data
        total_listings = len(listings_data)
        active_listings = len([l for l in listings_data if l.get(\'status\') in [\'FOR_SALE\', \'FOR_LEASE\', \'COMING_SOON\']])
        sold_listings = len([l for l in listings_data if l.get(\'status\') in [\'SOLD\', \'LEASED\']])
        pending_listings = len([l for l in listings_data if l.get(\'status\') in [\'PENDING_SALE\', \'PENDING_LEASE\']])
        
        # Calculate average listing price
        listing_prices = [l.get(\'price\', {}).get(\'list_price\', 0) for l in listings_data if l.get(\'price\', {}).get(\'list_price\')]
        avg_listing_price = sum(listing_prices) / len(listing_prices) if listing_prices else 0
        
        # Process orders data
        total_orders = len(orders_data)
        paid_orders = len([o for o in orders_data if o.get(\'payment_status\') == \'PAID\'])
        fulfilled_orders = len([o for o in orders_data if o.get(\'fulfillment_status\') == \'FULFILLED\'])
        
        # Calculate total order revenue
        order_amounts = [o.get(\'total_amount\', 0) for o in orders_data if o.get(\'payment_status\') == \'PAID\']
        total_order_revenue = sum(order_amounts) / 100 if order_amounts else 0  # Convert from cents
        avg_order_value = total_order_revenue / len(order_amounts) if order_amounts else 0
        
        # Create listings by status chart data
        status_counts = {}
        for listing in listings_data:
            status = listing.get(\'status\', \'UNKNOWN\')
            status_counts[status] = status_counts.get(status, 0) + 1
        
        listings_by_status = [{\'status\': status, \'count\': count} for status, count in status_counts.items()]
        
        # Create recent listings
        recent_listings = []
        for listing in listings_data[:10]:  # Get first 10 for recent listings
            recent_listings.append({
                \'id\': listing.get(\'id\'),
                \'address\': listing.get(\'address\', {}).get(\'unparsed_address\', \'No address\'),
                \'status\': listing.get(\'status\'),
                \'price\': listing.get(\'price\', {}).get(\'list_price_formatted\', \'N/A\'),
                \'bedrooms\': listing.get(\'building\', {}).get(\'bedrooms\'),
                \'bathrooms\': listing.get(\'building\', {}).get(\'bathrooms\'),
                \'square_feet\': listing.get(\'building\', {}).get(\'square_feet\'),
                \'listing_agent\': listing.get(\'list_agent\', {}).get(\'name\', \'No agent\')
            })
        
        # Create recent orders
        recent_orders = []
        for order in orders_data[:10]:  # Get first 10 for recent orders
            recent_orders.append({
                \'id\': order.get(\'id\'),
                \'identifier\': order.get(\'identifier\', \'No identifier\'),
                \'status\': order.get(\'order_status\'),
                \'payment_status\': order.get(\'payment_status\'),
                \'fulfillment_status\': order.get(\'fulfillment_status\'),
                \'total_amount\': order.get(\'total_amount\', 0) / 100,  # Convert from cents
                \'customer_name\': order.get(\'customer\', {}).get(\'name\', \'No customer\'),
                \'address\': order.get(\'address\', {}).get(\'unparsed_address\', \'No address\')
            })
        
        # Create order status breakdown
        order_status_counts = {}
        for order in orders_data:
            status = order.get(\'payment_status\', \'UNKNOWN\')
            order_status_counts[status] = order_status_counts.get(status, 0) + 1
        
        order_status_breakdown = [{\'status\': status, \'count\': count} for status, count in order_status_counts.items()]
        
        dashboard_data = {
            \'overview\': {
                \'total_listings\': total_listings,
                \'active_listings\': active_listings,
                \'sold_listings\': sold_listings,
                \'pending_listings\': pending_listings,
                \'avg_listing_price\': avg_listing_price,
                \'total_orders\': total_orders,
                \'paid_orders\': paid_orders,
                \'fulfilled_orders\': fulfilled_orders,
                \'total_order_revenue\': total_order_revenue,
                \'avg_order_value\': avg_order_value
            },
            \'listings_by_status\': listings_by_status,
            \'recent_listings\': recent_listings,
            \'recent_orders\': recent_orders,
            \'order_status_breakdown\': order_status_breakdown
        }
        
        print("Fetching Aryeo dashboard data...")
        return jsonify(dashboard_data)
        
    except Exception as e:
        print(f"Error fetching Aryeo dashboard data: {str(e)}")
        return jsonify({\'error\': \'Internal server error\', \'message\': str(e)}), 500

# Serve the React app
@app.route(\'/\')
def serve_react_app():
    return send_from_directory(app.static_folder, \'index.html\')

@app.route(\'/<path:path>\')
def serve_static_files(path):
    try:
        return send_from_directory(app.static_folder, path)
    except:
        # If file not found, serve the React app (for client-side routing)
        return send_from_directory(app.static_folder, \'index.html\')

if __name__ == \'__main__\':
    app.run(host=\'0.0.0.0\', port=5000, debug=True)


