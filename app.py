from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from functools import wraps

# Initialize the Flask application
app = Flask(__name__)

# Configure the SQLite database
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///books.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'super_secret_key'

db = SQLAlchemy(app)

# Define the Database Model for a Book
class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, nullable=False)

# Define the Database Model for User (for login)
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Create the database automatically
with app.app_context():
    db.create_all()
    # Create default admin user if not exists
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', password='admin123')
        db.session.add(admin)
        db.session.commit()

# Route 1: Home Page - View all books
@app.route('/')
def index():
    books = Book.query.all()
    # Calculate total value for each book and total inventory value
    for book in books:
        book.total_value = book.price * book.stock
    total_inventory_value = sum(book.total_value for book in books)
    return render_template('index.html', books=books, total_inventory_value=total_inventory_value)

# Route: Login page
@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        if user and user.password == password:
            session['user_id'] = user.id
            return redirect(url_for('index'))
        else:
            error = 'Invalid username or password'
    
    return render_template('login.html', error=error)

# Route: Logout
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('index'))

# Route 2: Add a new book to inventory (Protected)
@app.route('/add', methods=['POST'])
@login_required
def add_book():
    title = request.form.get('title')
    author = request.form.get('author')
    price = request.form.get('price')
    stock = request.form.get('stock')

    new_book = Book(title=title, author=author, price=float(price), stock=int(stock))
    db.session.add(new_book)
    db.session.commit()
    
    return redirect(url_for('index'))

# Route 3: Sell a book (reduce stock by 1) (Protected)
@app.route('/sell/<int:book_id>')
@login_required
def sell_book(book_id):
    book = Book.query.get_or_404(book_id)
    
    if book.stock > 0:
        book.stock -= 1
        db.session.commit()
        
    return redirect(url_for('index'))

# Route 4: Edit a book (Protected)
@app.route('/edit/<int:book_id>', methods=['GET', 'POST'])
@login_required
def edit_book(book_id):
    book = Book.query.get_or_404(book_id)
    
    if request.method == 'POST':
        # Update the book with the new form data
        book.title = request.form.get('title')
        book.author = request.form.get('author')
        book.price = float(request.form.get('price'))
        book.stock = int(request.form.get('stock'))
        
        # Save changes to database
        db.session.commit()
        return redirect(url_for('index'))
        
    # If it's a GET request, show the edit page with current book data
    return render_template('edit.html', book=book)

# Run the application
if __name__ == '__main__':
    app.run(debug=True)