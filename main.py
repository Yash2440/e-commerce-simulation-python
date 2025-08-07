import os
import bcrypt
from models import Admin, Customer, User, load_from_file, save_to_file, PRODUCTS_FILE, USERS_FILE, ORDERS_FILE, DATA_DIR

def create_data_directory():
    """Ensures the data directory exists."""
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)

def register_user(is_admin=False):
    """Handles user registration for both customers and admins."""
    users = load_from_file(USERS_FILE)
    while True:
        username = input("Enter username: ").strip()
        if any(u['username'] == username for u in users):
            print("Username already taken. Please choose another.")
        else:
            break
    
    while True:
        email = input("Enter email: ").strip()
        if any(u['email'] == email for u in users):
            print("Email already registered. Please choose another or log in.")
        else:
            break

    password = input("Enter password: ")
    hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    if is_admin:
        new_user = Admin(username, email, hashed_password)
    else:
        address = input("Enter your address: ")
        new_user = Customer(username, email, hashed_password, address)
    
    users.append(new_user.to_dict())
    save_to_file(users, USERS_FILE)
    print(f"{'Admin' if is_admin else 'Customer'} registered successfully!")
    return new_user

def login_user():
    """Handles user login."""
    users_data = load_from_file(USERS_FILE)
    username = input("Enter username: ")
    password = input("Enter password: ")

    for user_data in users_data:
        if user_data['username'] == username:
            if bcrypt.checkpw(password.encode('utf-8'), user_data['password'].encode('utf-8')):
                print("Login successful!")
                if user_data.get('is_admin'):
                    return Admin(user_data['username'], user_data['email'], user_data['password'])
                else:
                    customer = Customer(user_data['username'], user_data['email'], user_data['password'], user_data['address'])
                    customer.cart = user_data.get('cart', []) # Load persistent cart
                    customer.orders = user_data.get('orders', []) # Load persistent orders
                    return customer
            else:
                print("Incorrect password.")
                return None
    print("User not found.")
    return None

def update_user_data(logged_in_user):
    """Updates the user's data in the users.json file."""
    users = load_from_file(USERS_FILE)
    for i, user_data in enumerate(users):
        if user_data['username'] == logged_in_user.username:
            users[i] = logged_in_user.to_dict()
            save_to_file(users, USERS_FILE)
            return
    print("Error: Could not find user to update.")


def main():
    create_data_directory()
    print("Welcome to the Python E-Commerce Simulation!")
    while True:
        print("\n1. Admin\n2. Customer\n3. Exit")
        choice = input("Choose user type: ")

        if choice == '1': # Admin
            print("\n--- Admin Access ---")
            print("1. Register Admin\n2. Admin Login")
            admin_choice = input("Enter choice: ")
            
            current_admin = None
            if admin_choice == '1':
                current_admin = register_user(is_admin=True)
            elif admin_choice == '2':
                current_admin = login_user()
            else:
                print("Invalid choice.")
                continue

            if current_admin and isinstance(current_admin, Admin):
                while True:
                    print("\n--- Admin Menu ---")
                    print("1. Add Product")
                    print("2. View Products")
                    print("3. Update Product")
                    print("4. Delete Product")
                    print("5. View All Orders")
                    print("6. Logout")
                    c = input("Enter choice: ")
                    if c == '1':
                        name = input("Product Name: ")
                        while True:
                            try:
                                price = float(input("Price: "))
                                if price <= 0:
                                    print("Price must be positive.")
                                    continue
                                break
                            except ValueError:
                                print("Invalid price. Please enter a number.")
                        while True:
                            try:
                                stock = int(input("Stock: "))
                                if stock < 0:
                                    print("Stock cannot be negative.")
                                    continue
                                break
                            except ValueError:
                                print("Invalid stock. Please enter an integer.")
                        current_admin.add_product(name, price, stock)
                    elif c == '2':
                        current_admin.view_products()
                    elif c == '3':
                        product_id = input("Enter product ID to update: ")
                        new_name = input("Enter new name (leave blank to keep current): ")
                        new_price_str = input("Enter new price (leave blank to keep current): ")
                        new_stock_str = input("Enter new stock (leave blank to keep current): ")

                        new_price = None
                        if new_price_str:
                            try:
                                new_price = float(new_price_str)
                                if new_price <= 0:
                                    print("Price must be positive. Update aborted.")
                                    new_price = None # Reset to skip update
                            except ValueError:
                                print("Invalid price format. Update aborted.")
                                new_price = None

                        new_stock = None
                        if new_stock_str:
                            try:
                                new_stock = int(new_stock_str)
                                if new_stock < 0:
                                    print("Stock cannot be negative. Update aborted.")
                                    new_stock = None
                            except ValueError:
                                print("Invalid stock format. Update aborted.")
                                new_stock = None
                        
                        current_admin.update_product(product_id, new_name, new_price, new_stock)
                    elif c == '4':
                        product_id = input("Enter product ID to delete: ")
                        current_admin.delete_product(product_id)
                    elif c == '5':
                        current_admin.view_all_orders()
                    elif c == '6':
                        current_admin = None
                        print("Admin logged out.")
                        break
                    else:
                        print("Invalid choice. Please try again.")

        elif choice == '2': # Customer
            print("\n--- Customer Access ---")
            print("1. Register Customer\n2. Customer Login")
            customer_choice = input("Enter choice: ")

            current_customer = None
            if customer_choice == '1':
                current_customer = register_user(is_admin=False)
            elif customer_choice == '2':
                current_customer = login_user()
            else:
                print("Invalid choice.")
                continue

            if current_customer and isinstance(current_customer, Customer):
                while True:
                    print("\n--- Customer Menu ---")
                    print("1. View Products")
                    print("2. Add to Cart")
                    print("3. View Cart")
                    print("4. Checkout")
                    print("5. View Order History")
                    print("6. Logout")
                    c = input("Enter choice: ")
                    if c == '1':
                        products = load_from_file(PRODUCTS_FILE)
                        if not products:
                            print("No products available yet.")
                        else:
                            print("\n--- AVAILABLE PRODUCTS ---")
                            for p in products:
                                print(f"ID: {p['id']} | Name: {p['name']} | Price: Rs.{p['price']:.2f} | Stock: {p['stock']}")
                    elif c == '2':
                        product_id = input("Enter product ID to add to cart: ")
                        while True:
                            try:
                                qty = int(input("Enter quantity: "))
                                if qty <= 0:
                                    print("Quantity must be positive.")
                                    continue
                                break
                            except ValueError:
                                print("Invalid quantity. Please enter an integer.")
                        current_customer.add_to_cart(product_id, qty)
                        update_user_data(current_customer) # Save cart state
                    elif c == '3':
                        current_customer.view_cart()
                    elif c == '4':
                        current_customer.checkout()
                        update_user_data(current_customer) # Save cart and order state
                    elif c == '5':
                        current_customer.view_order_history()
                    elif c == '6':
                        update_user_data(current_customer) # Save any final cart/order changes
                        current_customer = None
                        print("Customer logged out.")
                        break
                    else:
                        print("Invalid choice. Please try again.")

        elif choice == '3':
            print("Thank you for using the Python E-Commerce Simulation. Goodbye! 👋")
            break
        else:
            print("Invalid input. Please try again.")

if __name__ == "__main__":
    main()