import uuid
import json
import os
import bcrypt # Import bcrypt for password hashing

# --- Data File Paths ---
DATA_DIR = "data"
PRODUCTS_FILE = os.path.join(DATA_DIR, "products.json")
USERS_FILE = os.path.join(DATA_DIR, "users.json")
ORDERS_FILE = os.path.join(DATA_DIR, "orders.json")

# --- Helper Functions ---
def save_to_file(data, filepath):
    """Saves data (list of dicts) to a JSON file."""
    try:
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=4)
    except IOError as e:
        print(f"Error saving to file {filepath}: {e}")

def load_from_file(filepath):
    """Loads data from a JSON file. Returns empty list if file not found or empty/invalid JSON."""
    if not os.path.exists(filepath) or os.stat(filepath).st_size == 0:
        return []
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON from {filepath}: {e}. File might be corrupted.")
        return []
    except IOError as e:
        print(f"Error loading from file {filepath}: {e}")
        return []

# --- Models ---
class User:
    def __init__(self, username, email, password):
        self.username = username
        self.email = email
        self.password = password # Hashed password
    
    def to_dict(self):
        # Base user dict. Admin and Customer will extend this.
        return {
            "username": self.username,
            "email": self.email,
            "password": self.password,
            "is_admin": False # Default, will be overridden by Admin class
        }

class Product:
    def __init__(self, name, price, stock):
        self.id = str(uuid.uuid4())[:8] # Generate a unique ID for each product
        self.name = name
        self.price = price
        self.stock = stock

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "price": self.price,
            "stock": self.stock
        }

class Order:
    def __init__(self, customer_username, items, total_amount):
        self.id = str(uuid.uuid4())[:8] # Unique order ID
        self.customer_username = customer_username
        self.items = items # List of dicts: {"product_id", "name", "price", "quantity"}
        self.total = total_amount

    def to_dict(self):
        return {
            "id": self.id,
            "customer_username": self.customer_username,
            "items": self.items,
            "total": self.total
        }

class Customer(User):
    def __init__(self, username, email, password, address):
        super().__init__(username, email, password)
        self.address = address
        self.cart = [] # List of dicts: {"product_id", "name", "price", "quantity"}
        self.orders = [] # List of dicts (from Order.to_dict())

    def to_dict(self):
        user_dict = super().to_dict()
        user_dict.update({
            "address": self.address,
            "cart": self.cart,
            "orders": self.orders,
            "is_admin": False
        })
        return user_dict

    def add_to_cart(self, product_id, quantity):
        products = load_from_file(PRODUCTS_FILE)
        product_found = False
        for p in products:
            if p['id'] == product_id:
                product_found = True
                if p['stock'] >= quantity:
                    # Check if item already in cart
                    for item in self.cart:
                        if item['product_id'] == product_id:
                            item['quantity'] += quantity
                            p['stock'] -= quantity # Update stock immediately in temporary products list
                            print(f"Added {quantity} more x {p['name']} to cart.")
                            return
                    
                    # If not in cart, add as new item
                    self.cart.append({
                        "product_id": p['id'],
                        "name": p['name'],
                        "price": p['price'],
                        "quantity": quantity
                    })
                    p['stock'] -= quantity # Update stock immediately in temporary products list
                    print(f"Added {quantity} x {p['name']} to cart.")
                    return
                else:
                    print(f"Sorry, only {p['stock']} of '{p['name']}' in stock.")
                    return
        if not product_found:
            print("Product not found.")

    def view_cart(self):
        if not self.cart:
            print("\n🛒 Your cart is empty.")
            return
        print("\n--- YOUR CART ---")
        total_cart_value = 0
        for item in self.cart:
            item_total = item['price'] * item['quantity']
            print(f"Product: {item['name']} | Quantity: {item['quantity']} | Unit Price: Rs.{item['price']:.2f} | Total: Rs.{item_total:.2f}")
            total_cart_value += item_total
        print(f"-------------------")
        print(f"Cart Total: Rs.{total_cart_value:.2f}")

    def checkout(self):
        if not self.cart:
            print("Cart is empty. Nothing to checkout.")
            return

        products = load_from_file(PRODUCTS_FILE)
        updated_products = []
        
        # Verify stock and prepare for update
        for cart_item in self.cart:
            for p in products:
                if p['id'] == cart_item['product_id']:
                    if p['stock'] < cart_item['quantity']:
                        print(f"Error: Not enough stock for {cart_item['name']}. Only {p['stock']} available.")
                        return # Abort checkout if any item has insufficient stock

        # If all stock is good, proceed with updating stock and creating order
        total_order_value = 0
        order_items_for_record = [] # To store simplified items for the order object

        for cart_item in self.cart:
            for p in products:
                if p['id'] == cart_item['product_id']:
                    p['stock'] -= cart_item['quantity']
                    item_total = cart_item['price'] * cart_item['quantity']
                    total_order_value += item_total
                    order_items_for_record.append({
                        "product_id": cart_item['product_id'],
                        "name": cart_item['name'],
                        "quantity": cart_item['quantity'],
                        "price": cart_item['price'] # Storing price at time of order
                    })
            updated_products.append(p) # Add the product (updated or not) to the new list

        save_to_file(products, PRODUCTS_FILE) # Save updated product stocks

        order = Order(self.username, order_items_for_record, total_order_value)
        orders_history = load_from_file(ORDERS_FILE)
        orders_history.append(order.to_dict())
        save_to_file(orders_history, ORDERS_FILE)
        
        self.orders.append(order.to_dict()) # Add to customer's personal order history

        print("\n--- ORDER PLACED SUCCESSFULLY ---")
        print(f"Order ID: {order.id} | Total Amount: Rs.{order.total:.2f}")
        print("Your items will be shipped to:", self.address)
        self.cart = [] # Clear cart after successful checkout

    def view_order_history(self):
        if not self.orders:
            print("\n📦 You haven't placed any orders yet.")
            return
        
        print("\n--- YOUR ORDER HISTORY ---")
        for order in self.orders:
            print(f"Order ID: {order['id']} | Total: Rs.{order['total']:.2f} | Items:")
            for item in order['items']:
                print(f"    - {item['name']} x{item['quantity']} (Rs.{item['price']:.2f} each)")
            print("-" * 30)


class Admin(User):
    def __init__(self, username, email, password):
        super().__init__(username, email, password)
        self.is_admin = True # Mark as admin

    def to_dict(self):
        user_dict = super().to_dict()
        user_dict['is_admin'] = True
        return user_dict

    def add_product(self, name, price, stock):
        products = load_from_file(PRODUCTS_FILE)
        product = Product(name, price, stock)
        products.append(product.to_dict())
        save_to_file(products, PRODUCTS_FILE)
        print(f"Product '{name}' (ID: {product.id}) added successfully! ✅")

    def view_products(self):
        products = load_from_file(PRODUCTS_FILE)
        if not products:
            print("\nNo products available yet.")
            return
        print("\n--- ALL PRODUCTS ---")
        for p in products:
            print(f"ID: {p['id']} | Name: {p['name']} | Price: Rs.{p['price']:.2f} | Stock: {p['stock']}")
    
    def update_product(self, product_id, new_name=None, new_price=None, new_stock=None):
        products = load_from_file(PRODUCTS_FILE)
        product_found = False
        for p in products:
            if p['id'] == product_id:
                product_found = True
                if new_name:
                    p['name'] = new_name
                if new_price is not None:
                    p['price'] = new_price
                if new_stock is not None:
                    p['stock'] = new_stock
                save_to_file(products, PRODUCTS_FILE)
                print(f"Product '{product_id}' updated successfully! ✨")
                return
        if not product_found:
            print(f"Product with ID '{product_id}' not found.")

    def delete_product(self, product_id):
        products = load_from_file(PRODUCTS_FILE)
        initial_count = len(products)
        products = [p for p in products if p['id'] != product_id]
        if len(products) < initial_count:
            save_to_file(products, PRODUCTS_FILE)
            print(f"Product '{product_id}' deleted successfully! 🗑️")
        else:
            print(f"Product with ID '{product_id}' not found.")

    def view_all_orders(self):
        orders = load_from_file(ORDERS_FILE)
        if not orders:
            print("\nNo orders placed yet.")
            return
        print("\n--- ALL CUSTOMER ORDERS ---")
        for order in orders:
            print(f"Order ID: {order['id']} | Customer: {order['customer_username']} | Total: Rs.{order['total']:.2f}")
            print("  Items:")
            for item in order['items']:
                print(f"    - {item['name']} x{item['quantity']} (Rs.{item['price']:.2f} each)")
            print("-" * 40)