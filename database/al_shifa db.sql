-- 1. Create the database and switch to it.
CREATE DATABASE IF NOT EXISTS al_shifa_db;
USE al_shifa_db;


-------------------------------------------------
-- 1. USERS TABLE (Authentication & Authorization)
-------------------------------------------------
CREATE TABLE users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(100) NOT NULL UNIQUE,
  email VARCHAR(255) NOT NULL UNIQUE,
  hashed_password VARCHAR(255) NOT NULL,
  role ENUM('customer', 'admin') DEFAULT 'customer',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;


-------------------------------------------------
-- 2. CUSTOMERS TABLE (Profile Management)
-------------------------------------------------
CREATE TABLE customers (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  name VARCHAR(255) NOT NULL,
  phone VARCHAR(20) NOT NULL UNIQUE,
  email VARCHAR(255) UNIQUE,
  address TEXT NOT NULL,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;



-------------------------------------------------
-- 3. PRODUCTS TABLE (Generic Medicine Details)
-------------------------------------------------
CREATE TABLE products (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  uses TEXT NOT NULL,
  side_effects TEXT   -- Details on product side effects for future use
) ENGINE=InnoDB;



-------------------------------------------------
-- 4. BRANDS TABLE (Brand-Specific Details)
-------------------------------------------------
CREATE TABLE brands (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  dosage VARCHAR(50) NOT NULL,
  product_id INT NOT NULL,
  FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
) ENGINE=InnoDB;


-------------------------------------------------
-- 5. INVENTORY TABLE (With Data Validation)
-------------------------------------------------
CREATE TABLE inventory (
  id INT AUTO_INCREMENT PRIMARY KEY,
  brand_id INT NOT NULL,
  price DECIMAL(10,2) NOT NULL,
  stock INT NOT NULL DEFAULT 0,
  availability ENUM('In Stock','Out of Stock')
     AS (
      CASE 
        WHEN stock > 0 THEN 'In Stock'
        ELSE 'Out of Stock'
      END
    ) STORED,
  CHECK (price >= 0),
  CHECK (stock >= 0),
  FOREIGN KEY (brand_id) REFERENCES brands(id) ON DELETE CASCADE
) ENGINE=InnoDB;



-------------------------------------------------
-- 6. ORDERS TABLE (With Data Validation)
-------------------------------------------------
CREATE TABLE orders (
  id INT AUTO_INCREMENT PRIMARY KEY,
  customer_id INT NOT NULL,
  delivery_charges DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  delivery_address TEXT NOT NULL,
  phone_number VARCHAR(20) NOT NULL,
  receiver_name VARCHAR(255) NOT NULL,
  total_price DECIMAL(10,2) NOT NULL,
  status ENUM('Pending', 'Confirmed', 'In Process', 'In Transit', 'Delivered', 'Cancelled') DEFAULT 'Pending',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  modified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CHECK (delivery_charges >= 0),
  CHECK (total_price >= 0),
  FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
) ENGINE=InnoDB;




-------------------------------------------------
-- 7. ORDER_ITEMS TABLE
-------------------------------------------------
CREATE TABLE order_items (
  order_id INT NOT NULL,
  brand_id INT NOT NULL,
  quantity INT NOT NULL DEFAULT 1,
  PRIMARY KEY (order_id, brand_id),
  CHECK (quantity > 0),
  FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
  FOREIGN KEY (brand_id) REFERENCES brands(id) ON DELETE CASCADE
) ENGINE=InnoDB;



-------------------------------------------------
-- 8. NOTIFICATIONS TABLE (For Product Availability)
-------------------------------------------------
CREATE TABLE notifications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  customer_id INT NOT NULL,
  brand_id INT NOT NULL,
  email VARCHAR(255) NOT NULL,
  status ENUM('Pending', 'Sent', 'Failed') DEFAULT 'Pending',
  FOREIGN KEY (brand_id) REFERENCES brands(id) ON DELETE CASCADE,
  FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-------------------------------------------------
-- 9. NOTIFICATION_LOGS TABLE
-------------------------------------------------
CREATE TABLE notification_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  notification_id INT NOT NULL,

  status VARCHAR(255) NOT NULL,
  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (notification_id) REFERENCES notifications(id) ON DELETE CASCADE
) ENGINE=InnoDB;


-------------------------------------------------
-- 10. FAQS TABLE
-------------------------------------------------
CREATE TABLE faqs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  question TEXT NOT NULL,
  answer TEXT NOT NULL
) ENGINE=InnoDB;



-------------------------------------------------
-- 11. AUDIT_LOGS TABLE (Optional Enhancement)
-------------------------------------------------
CREATE TABLE audit_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  table_name VARCHAR(255) NOT NULL,
  record_id INT NOT NULL,
  action VARCHAR(50) NOT NULL,
  old_values TEXT,
  new_values TEXT,
  changed_by VARCHAR(255),
  changed_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-------------------------------------------------
-- PERFORMANCE ENHANCEMENTS: INDEXES
-------------------------------------------------
CREATE INDEX idx_orders_customer_id ON orders(customer_id);
CREATE INDEX idx_order_items_order_id ON order_items(order_id);
CREATE INDEX idx_order_items_brand_id ON order_items(brand_id);
CREATE INDEX idx_notifications_brand_id ON notifications(brand_id);










