import requests
from flask import Blueprint, jsonify
from datetime import datetime, timedelta
import logging

aryeo_bp = Blueprint('aryeo', __name__)

# Aryeo API configuration
ARYEO_API_KEY = "134124|PQi2mETAOXn1yoWdTrWlkko77BkLxLKLajG3WA7d"
ARYEO_BASE_URL = "https://api.aryeo.com/v1"

def get_aryeo_headers():
    """Get headers for Aryeo API requests"""
    return {
        'Authorization': f'Bearer {ARYEO_API_KEY}',
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }

@aryeo_bp.route('/health', methods=['GET'])
def aryeo_health_check():
    """Health check endpoint for Aryeo API"""
    try:
        # Test Aryeo connection by fetching a small amount of data
        response = requests.get(
            f"{ARYEO_BASE_URL}/listings",
            headers=get_aryeo_headers(),
            params={'per_page': 1},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            return jsonify({
                'status': 'healthy',
                'aryeo_connected': True,
                'api_response': 'success'
            })
        else:
            return jsonify({
                'status': 'error',
                'aryeo_connected': False,
                'error': f'API returned status {response.status_code}'
            }), 500
            
    except Exception as e:
        return jsonify({
            'status': 'error',
            'aryeo_connected': False,
            'error': str(e)
        }), 500

@aryeo_bp.route('/listings', methods=['GET'])
def get_listings():
    """Get listings from Aryeo API"""
    try:
        print("Fetching listings from Aryeo...")
        
        # Fetch listings with relevant includes
        response = requests.get(
            f"{ARYEO_BASE_URL}/listings",
            headers=get_aryeo_headers(),
            params={
                'include': 'list_agent,images',
                'per_page': 50,
                'sort': '-created_at'
            },
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"Found {len(data.get('data', []))} listings")
            return jsonify(data)
        else:
            print(f"Aryeo API error: {response.status_code} - {response.text}")
            return jsonify({
                'error': 'Failed to fetch listings',
                'status_code': response.status_code,
                'message': response.text
            }), response.status_code
            
    except Exception as e:
        print(f"Error fetching listings: {str(e)}")
        return jsonify({'error': 'Internal server error', 'message': str(e)}), 500

@aryeo_bp.route('/orders', methods=['GET'])
def get_orders():
    """Get orders from Aryeo API"""
    try:
        print("Fetching orders from Aryeo...")
        
        # Fetch orders with relevant includes
        response = requests.get(
            f"{ARYEO_BASE_URL}/orders",
            headers=get_aryeo_headers(),
            params={
                'include': 'items,customer,listing',
                'per_page': 50,
                'sort': '-created_at'
            },
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"Found {len(data.get('data', []))} orders")
            return jsonify(data)
        else:
            print(f"Aryeo API error: {response.status_code} - {response.text}")
            return jsonify({
                'error': 'Failed to fetch orders',
                'status_code': response.status_code,
                'message': response.text
            }), response.status_code
            
    except Exception as e:
        print(f"Error fetching orders: {str(e)}")
        return jsonify({'error': 'Internal server error', 'message': str(e)}), 500

@aryeo_bp.route('/dashboard-data', methods=['GET'])
def get_aryeo_dashboard_data():
    """Get comprehensive dashboard data from Aryeo API"""
    try:
        print("Fetching Aryeo dashboard data...")
        
        # Fetch listings
        listings_response = requests.get(
            f"{ARYEO_BASE_URL}/listings",
            headers=get_aryeo_headers(),
            params={
                'include': 'list_agent',
                'per_page': 100,
                'sort': '-created_at'
            },
            timeout=30
        )
        
        # Fetch orders
        orders_response = requests.get(
            f"{ARYEO_BASE_URL}/orders",
            headers=get_aryeo_headers(),
            params={
                'include': 'items,customer',
                'per_page': 100,
                'sort': '-created_at'
            },
            timeout=30
        )
        
        if listings_response.status_code != 200:
            raise Exception(f"Listings API error: {listings_response.status_code}")
        
        if orders_response.status_code != 200:
            raise Exception(f"Orders API error: {orders_response.status_code}")
        
        listings_data = listings_response.json().get('data', [])
        orders_data = orders_response.json().get('data', [])
        
        print(f"Processing {len(listings_data)} listings and {len(orders_data)} orders")
        
        # Process listings data
        total_listings = len(listings_data)
        active_listings = len([l for l in listings_data if l.get('status') in ['FOR_SALE', 'FOR_LEASE', 'COMING_SOON']])
        sold_listings = len([l for l in listings_data if l.get('status') in ['SOLD', 'LEASED']])
        pending_listings = len([l for l in listings_data if l.get('status') in ['PENDING_SALE', 'PENDING_LEASE']])
        
        # Calculate average listing price
        listing_prices = [l.get('price', {}).get('list_price', 0) for l in listings_data if l.get('price', {}).get('list_price')]
        avg_listing_price = sum(listing_prices) / len(listing_prices) if listing_prices else 0
        
        # Process orders data
        total_orders = len(orders_data)
        paid_orders = len([o for o in orders_data if o.get('payment_status') == 'PAID'])
        fulfilled_orders = len([o for o in orders_data if o.get('fulfillment_status') == 'FULFILLED'])
        
        # Calculate total order revenue
        order_amounts = [o.get('total_amount', 0) for o in orders_data if o.get('payment_status') == 'PAID']
        total_order_revenue = sum(order_amounts) / 100 if order_amounts else 0  # Convert from cents
        avg_order_value = total_order_revenue / len(order_amounts) if order_amounts else 0
        
        # Create listings by status chart data
        status_counts = {}
        for listing in listings_data:
            status = listing.get('status', 'UNKNOWN')
            status_counts[status] = status_counts.get(status, 0) + 1
        
        listings_by_status = [{'status': status, 'count': count} for status, count in status_counts.items()]
        
        # Create recent listings (last 30 days)
        thirty_days_ago = datetime.now() - timedelta(days=30)
        recent_listings = []
        for listing in listings_data[:10]:  # Get first 10 for recent listings
            recent_listings.append({
                'id': listing.get('id'),
                'address': listing.get('address', {}).get('unparsed_address', 'No address'),
                'status': listing.get('status'),
                'price': listing.get('price', {}).get('list_price_formatted', 'N/A'),
                'bedrooms': listing.get('building', {}).get('bedrooms'),
                'bathrooms': listing.get('building', {}).get('bathrooms'),
                'square_feet': listing.get('building', {}).get('square_feet'),
                'listing_agent': listing.get('list_agent', {}).get('name', 'No agent')
            })
        
        # Create recent orders
        recent_orders = []
        for order in orders_data[:10]:  # Get first 10 for recent orders
            recent_orders.append({
                'id': order.get('id'),
                'identifier': order.get('identifier', 'No identifier'),
                'status': order.get('order_status'),
                'payment_status': order.get('payment_status'),
                'fulfillment_status': order.get('fulfillment_status'),
                'total_amount': order.get('total_amount', 0) / 100,  # Convert from cents
                'customer_name': order.get('customer', {}).get('name', 'No customer'),
                'address': order.get('address', {}).get('unparsed_address', 'No address')
            })
        
        # Create order status breakdown
        order_status_counts = {}
        for order in orders_data:
            status = order.get('payment_status', 'UNKNOWN')
            order_status_counts[status] = order_status_counts.get(status, 0) + 1
        
        order_status_breakdown = [{'status': status, 'count': count} for status, count in order_status_counts.items()]
        
        dashboard_data = {
            'overview': {
                'total_listings': total_listings,
                'active_listings': active_listings,
                'sold_listings': sold_listings,
                'pending_listings': pending_listings,
                'avg_listing_price': avg_listing_price,
                'total_orders': total_orders,
                'paid_orders': paid_orders,
                'fulfilled_orders': fulfilled_orders,
                'total_order_revenue': total_order_revenue,
                'avg_order_value': avg_order_value
            },
            'listings_by_status': listings_by_status,
            'recent_listings': recent_listings,
            'recent_orders': recent_orders,
            'order_status_breakdown': order_status_breakdown
        }
        
        print("Aryeo dashboard data prepared successfully")
        return jsonify(dashboard_data)
        
    except Exception as e:
        print(f"Error fetching Aryeo dashboard data: {str(e)}")
        return jsonify({'error': 'Internal server error', 'message': str(e)}), 500

