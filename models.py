import json
import hashlib
import os
import uuid
import sys
import io
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from abc import ABC, abstractmethod


class DataManager:
    """Singleton pattern for JSON data persistence"""
    _instance = None
    DATA_DIR = "data"
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._ensure_data_dir()
        return cls._instance
    
    @classmethod
    def _ensure_data_dir(cls):
        if not os.path.exists(cls.DATA_DIR):
            os.makedirs(cls.DATA_DIR)
    
    def read_json(self, filename: str) -> Dict:
        filepath = os.path.join(self.DATA_DIR, filename)
        if not os.path.exists(filepath):
            return {}
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # Ensure we always return a dict, never a list
                if isinstance(data, list):
                    return {}
                return data if isinstance(data, dict) else {}
        except:
            return {}
    
    def write_json(self, filename: str, data: Dict):
        filepath = os.path.join(self.DATA_DIR, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
class User:
    """User entity with secure password handling"""
    def __init__(self, user_id: str, email: str, password_hash: str, 
                 username: str, created_at: str, reset_token: Optional[str] = None):
        self.user_id = user_id
        self.email = email
        self.password_hash = password_hash
        self.username = username
        self.created_at = created_at
        self.reset_token = reset_token
    
    def to_dict(self) -> Dict:
        return {
            "user_id": self.user_id,
            "email": self.email,
            "password_hash": self.password_hash,
            "username": self.username,
            "created_at": self.created_at,
            "reset_token": self.reset_token
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'User':
        return cls(**data)
    
    @staticmethod
    def hash_password(password: str) -> str:
        """SHA-256 hashing with salt simulation via multiple iterations"""
        hash_obj = hashlib.sha256()
        hash_obj.update(password.encode('utf-8'))
        # Simple iteration for additional security
        for _ in range(1000):
            hash_obj.update(hash_obj.digest())
        return hash_obj.hexdigest()
    
    def verify_password(self, password: str) -> bool:
        return self.password_hash == self.hash_password(password)


class AuthManager:
    """Handles authentication and user management"""
    def __init__(self):
        self.data_manager = DataManager()
        self.users_file = "users.json"
    
    def get_all_users(self) -> Dict[str, User]:
        data = self.data_manager.read_json(self.users_file)
        # Ensure data is a dict before processing
        if not isinstance(data, dict):
            return {}
        result = {}
        for uid, u in data.items():
            if isinstance(u, dict):
                result[uid] = User.from_dict(u)
        return result
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        users = self.get_all_users()
        for user in users.values():
            if user.email.lower() == email.lower():
                return user
        return None
    
    def get_user_by_id(self, user_id: str) -> Optional[User]:
        users = self.get_all_users()
        return users.get(user_id)
    
    def signup(self, email: str, password: str, username: str) -> Tuple[bool, str, Optional[User]]:
        if self.get_user_by_email(email):
            return False, "Email already registered", None
        
        user_id = str(uuid.uuid4())
        password_hash = User.hash_password(password)
        created_at = datetime.now().isoformat()
        
        user = User(user_id, email, password_hash, username, created_at)
        
        users = self.get_all_users()
        users[user_id] = user
        self.data_manager.write_json(self.users_file, 
                                     {uid: u.to_dict() for uid, u in users.items()})
        
        return True, "Registration successful", user
    
    def login(self, email: str, password: str) -> Tuple[bool, str, Optional[User]]:
        user = self.get_user_by_email(email)
        if not user:
            return False, "User not found", None
        
        if user.verify_password(password):
            return True, "Login successful", user
        return False, "Invalid password", None
    
    def generate_reset_token(self, email: str) -> Optional[str]:
        user = self.get_user_by_email(email)
        if not user:
            return None
        
        token = str(uuid.uuid4())
        user.reset_token = token
        
        users = self.get_all_users()
        users[user.user_id] = user
        self.data_manager.write_json(self.users_file, 
                                     {uid: u.to_dict() for uid, u in users.items()})
        return token
    
    def reset_password(self, token: str, new_password: str) -> bool:
        users = self.get_all_users()
        for user in users.values():
            if user.reset_token == token:
                user.password_hash = User.hash_password(new_password)
                user.reset_token = None
                self.data_manager.write_json(self.users_file, 
                                             {uid: u.to_dict() for uid, u in users.items()})
                return True
        return False

class Lesson:
    """Represents a single learning module"""
    def __init__(self, lesson_id: int, title: str, description: str, 
                 content: Dict, code_example: str, practice_task: str,
                 analogy: str, key_notes: List[str], order: int):
        self.lesson_id = lesson_id
        self.title = title
        self.description = description
        self.content = content  # Dict with sections
        self.code_example = code_example
        self.practice_task = practice_task
        self.analogy = analogy
        self.key_notes = key_notes
        self.order = order
    
    def to_dict(self) -> Dict:
        return {
            "lesson_id": self.lesson_id,
            "title": self.title,
            "description": self.description,
            "content": self.content,
            "code_example": self.code_example,
            "practice_task": self.practice_task,
            "analogy": self.analogy,
            "key_notes": self.key_notes,
            "order": self.order
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Lesson':
        return cls(
            lesson_id=data.get('lesson_id', 0),
            title=data.get('title', ''),
            description=data.get('description', ''),
            content=data.get('content', {}),
            code_example=data.get('code_example', ''),
            practice_task=data.get('practice_task', ''),
            analogy=data.get('analogy', ''),
            key_notes=data.get('key_notes', []),
            order=data.get('order', 0)
        )

class LessonManager:
    """Manages curriculum and lesson data"""
    def __init__(self):
        self.data_manager = DataManager()
        self.lessons_file = "lessons.json"
        self._initialize_lessons()
    
    def _create_curriculum(self) -> List[Lesson]:
        """Create the 12-lesson curriculum - MUST be defined before _initialize_lessons"""
        curriculum = [
            Lesson(
                1, "Variables", "Storing data in memory",
                {
                    "introduction": "Variables are containers for storing data values.",
                    "explanation": "In Python, variables are created when you assign a value to them. Python is dynamically typed, meaning you don't need to declare the type.",
                    "syntax": "variable_name = value"
                },
                "name = 'Alice'\nage = 25\npi = 3.14159\nis_student = True",
                "Create variables to store your name, age, and favorite number, then print them.",
                "Think of variables as labeled boxes. You put something in a box and write a label on it so you can find it later.",
                ["Variable names are case-sensitive", "Must start with letter or underscore", "Cannot use reserved keywords"],
                1
            ),
            Lesson(
                2, "Data Types", "Understanding different types of data",
                {
                    "introduction": "Python has several built-in data types including strings, integers, floats, and booleans.",
                    "explanation": "Each data type represents different kinds of values and supports different operations.",
                    "types": "str, int, float, bool, list, tuple, dict"
                },
                "text = 'Hello'\nnumber = 42\ndecimal = 3.14\nflag = True\nprint(type(text))  # <class 'str'>",
                "Create one variable of each type and print their types using type().",
                "Data types are like different sizes and shapes of containers. You wouldn't put soup on a plate!",
                ["Use type() to check data types", "Strings are immutable", "Booleans are True/False only"],
                2
            ),
            Lesson(
                3, "Conditions", "Decision making in code",
                {
                    "introduction": "Conditional statements allow your program to make decisions based on conditions.",
                    "explanation": "Using if, elif, and else statements, you can control the flow of execution.",
                    "logic": "if condition: execute_this"
                },
                "score = 85\nif score >= 90:\n    grade = 'A'\nelif score >= 80:\n    grade = 'B'\nelse:\n    grade = 'C'\nprint(grade)",
                "Write a program that checks if a number is positive, negative, or zero.",
                "Conditions are like traffic lights. Red means stop (if), yellow means caution (elif), green means go (else).",
                ["Indentation matters in Python", "Use == for comparison, not =", "Conditions evaluate to True/False"],
                3
            ),
            Lesson(
                4, "Loops", "Repeating actions efficiently",
                {
                    "introduction": "Loops allow you to repeat code blocks multiple times.",
                    "explanation": "For loops iterate over sequences. While loops continue while a condition is true.",
                    "types": "for item in sequence: / while condition:"
                },
                "# For loop\nfor i in range(5):\n    print(i)\n\n# While loop\ncount = 0\nwhile count < 3:\n    print(count)\n    count += 1",
                "Write a loop that prints all even numbers from 0 to 20.",
                "Loops are like a playlist on repeat, or washing dishes—same action, different items.",
                ["range() generates number sequences", "Avoid infinite loops", "break exits the loop early"],
                4
            ),
            Lesson(
                5, "Functions", "Reusable blocks of code",
                {
                    "introduction": "Functions are reusable blocks of code that perform specific tasks.",
                    "explanation": "Define once, call many times. Can accept parameters and return values.",
                    "syntax": "def function_name(parameters):"
                },
                "def greet(name):\n    return f'Hello, {name}!'\n\nmessage = greet('Python')\nprint(message)  # Hello, Python!",
                "Create a function that calculates the area of a rectangle given width and height.",
                "Functions are like recipes. Write the recipe once, cook the dish many times with different ingredients.",
                ["Functions must be defined before calling", "Return exits the function", "Parameters are local to the function"],
                5
            ),
            Lesson(
                6, "Lists", "Ordered, mutable collections",
                {
                    "introduction": "Lists store multiple items in a single variable, ordered and changeable.",
                    "explanation": "Lists allow duplicates, are indexed starting at 0, and support various methods.",
                    "operations": "append(), remove(), pop(), sort(), slice[:]"
                },
                "fruits = ['apple', 'banana', 'cherry']\nfruits.append('date')\nprint(fruits[0])  # apple\nprint(fruits[-1])  # date",
                "Create a list of 5 numbers, find the maximum, minimum, and calculate the average.",
                "Lists are like train cars connected together. Each car has a number (index) and you can add or remove cars.",
                ["Indexes start at 0", "Negative indexes count from end", "Lists are mutable (changeable)"],
                6
            ),
            Lesson(
                7, "Tuples", "Ordered, immutable collections",
                {
                    "introduction": "Tuples are ordered, unchangeable collections, written with round parentheses.",
                    "explanation": "Once created, tuples cannot be modified (immutable), making them safer and faster.",
                    "use_case": "Use for data that shouldn't change, like coordinates."
                },
                "coordinates = (10, 20)\nx, y = coordinates  # Unpacking\nprint(x)  # 10",
                "Create a tuple with your name and birth year, then unpack it into separate variables.",
                "Tuples are like a sealed package. Once packed, you can't change the contents without opening a new package.",
                ["Tuples are immutable", "Faster than lists", "Can be used as dictionary keys"],
                7
            ),
            Lesson(
                8, "Sets", "Unordered collections of unique elements",
                {
                    "introduction": "Sets are unordered collections with no duplicate elements.",
                    "explanation": "Sets support mathematical operations like union, intersection, and difference.",
                    "operations": "add(), remove(), union(|), intersection(&), difference(-)"
                },
                "a = {1, 2, 3, 4}\nb = {3, 4, 5, 6}\nprint(a & b)  # {3, 4} - intersection\nprint(a | b)  # {1, 2, 3, 4, 5, 6} - union",
                "Create two sets of numbers and find their intersection and union.",
                "Sets are like unique guest lists. Even if you try to add the same person twice, they only appear once.",
                ["No duplicates allowed", "Unordered (no indexing)", "Highly optimized for membership testing"],
                8
            ),
            Lesson(
                9, "Dictionaries", "Key-value pair mappings",
                {
                    "introduction": "Dictionaries store data in key-value pairs, like a real dictionary (word: definition).",
                    "explanation": "Keys must be unique and immutable. Values can be any type.",
                    "access": "dict[key] or dict.get(key)"
                },
                "person = {'name': 'John', 'age': 30}\nprint(person['name'])  # John\nperson['city'] = 'New York'  # Add new key",
                "Create a dictionary representing a book with title, author, and year, then print each value.",
                "Dictionaries are like filing cabinets. The key is the label on the folder, the value is the contents inside.",
                ["Keys must be unique", "Values can be any type", "Use .get() to avoid KeyError"],
                9
            ),
            Lesson(
                10, "Classes & Objects", "Object-Oriented Programming basics",
                {
                    "introduction": "Classes are blueprints for creating objects. Objects encapsulate data and behavior.",
                    "explanation": "Define attributes (data) and methods (functions) that operate on that data.",
                    "syntax": "class ClassName: def __init__(self): ..."
                },
                "class Dog:\n    def __init__(self, name):\n        self.name = name\n    \n    def bark(self):\n        return f'{self.name} says Woof!'\n\nmy_dog = Dog('Buddy')\nprint(my_dog.bark())",
                "Create a Car class with attributes for make, model, and year. Add a method to display info.",
                "A class is like a cookie cutter. The cookie cutter defines the shape, each cookie is an object.",
                ["__init__ is the constructor", "self refers to the instance", "Classes encapsulate data and behavior"],
                10
            ),
            Lesson(
                11, "Inheritance", "Extending classes",
                {
                    "introduction": "Inheritance allows a class to inherit attributes and methods from another class.",
                    "explanation": "The child class (subclass) inherits from parent class (superclass) and can add or override.",
                    "syntax": "class Child(Parent):"
                },
                "class Animal:\n    def __init__(self, name):\n        self.name = name\n\nclass Cat(Animal):\n    def speak(self):\n        return f'{self.name} says Meow'\n\nkitty = Cat('Whiskers')\nprint(kitty.speak())",
                "Create a base Vehicle class and derived ElectricVehicle class that adds battery capacity.",
                "Inheritance is like genetic inheritance. You get traits from your parents but can develop your own unique traits too.",
                ["Promotes code reuse", "is-a relationship", "Use super() to call parent methods"],
                11
            ),
            Lesson(
                12, "Abstraction", "Hiding complexity, showing essentials",
                {
                    "introduction": "Abstraction hides complex implementation details and shows only essential features.",
                    "explanation": "Abstract base classes define interfaces that subclasses must implement.",
                    "concept": "Think of a car dashboard—you see the speedometer, not the engine mechanics."
                },
                "from abc import ABC, abstractmethod\n\nclass Shape(ABC):\n    @abstractmethod\n    def area(self):\n        pass\n\nclass Rectangle(Shape):\n    def __init__(self, w, h):\n        self.w = w\n        self.h = h\n    def area(self):\n        return self.w * self.h",
                "Create an abstract Payment class with abstract method process_payment(). Implement CreditCard class.",
                "Abstraction is like using a TV remote. You press power, you don't need to know the electronics inside.",
                ["ABC module for abstract classes", "@abstractmethod decorator", "Cannot instantiate abstract classes"],
                12
            )
        ]
        return curriculum
    
    def _initialize_lessons(self):
        """Create default lessons if none exist"""
        if not self.data_manager.read_json(self.lessons_file):
            lessons = self._create_curriculum()
            self.data_manager.write_json(self.lessons_file, 
                                       {str(l.lesson_id): l.to_dict() for l in lessons})
    
    def get_all_lessons(self) -> List[Lesson]:
        data = self.data_manager.read_json(self.lessons_file)
        return [Lesson.from_dict(l) for l in data.values()]
    
    def get_lesson(self, lesson_id: int) -> Optional[Lesson]:
        data = self.data_manager.read_json(self.lessons_file)
        if str(lesson_id) in data:
            return Lesson.from_dict(data[str(lesson_id)])
        return None


class CodeRunner:
    """Safely executes Python code and returns output"""
    def __init__(self):
        self.timeout = 5  # seconds
    
    def run(self, code: str) -> Dict[str, Any]:
        """Execute code in restricted environment"""
        output = io.StringIO()
        error = io.StringIO()
        
        # Restricted globals for safety
        safe_globals = {
            "__builtins__": {
                "print": print,
                "len": len,
                "range": range,
                "str": str,
                "int": int,
                "float": float,
                "list": list,
                "dict": dict,
                "tuple": tuple,
                "set": set,
                "abs": abs,
                "sum": sum,
                "min": min,
                "max": max,
                "round": round,
                "True": True,
                "False": False,
                "None": None,
                "type": type,
                "sorted": sorted,
                "enumerate": enumerate,
                "zip": zip,
                "map": map,
                "filter": filter,
                "input": lambda x="": "",  # Mock input
            }
        }
        
        local_vars = {}
        
        try:
            # Redirect stdout/stderr
            old_stdout = sys.stdout
            old_stderr = sys.stderr
            sys.stdout = output
            sys.stderr = error
            
            # Execute code
            exec(code, safe_globals, local_vars)
            
            # Restore stdout/stderr
            sys.stdout = old_stdout
            sys.stderr = old_stderr
            
            return {
                "success": True,
                "output": output.getvalue(),
                "error": None,
                "variables": {k: str(v) for k, v in local_vars.items() if not k.startswith('_')}
            }
            
        except Exception as e:
            sys.stdout = old_stdout
            sys.stderr = old_stderr
            
            return {
                "success": False,
                "output": output.getvalue(),
                "error": str(e),
                "variables": {}
            }


class HintEngine:
    """Provides intelligent hints for code errors"""
    def __init__(self):
        self.common_errors = {
            "SyntaxError": "Check your syntax. Missing colon (:) after if/for/while/def?",
            "IndentationError": "Python requires consistent indentation. Check your spaces/tabs.",
            "NameError": "Variable not defined. Did you spell it correctly?",
            "TypeError": "Wrong type used. Check if you're mixing strings and numbers.",
            "IndexError": "List index out of range. Check the length of your list.",
            "KeyError": "Dictionary key not found. Use .get() or check if key exists.",
            "ZeroDivisionError": "Cannot divide by zero. Add a check for zero denominator."
        }
    
    def analyze_error(self, error_msg: str) -> str:
        """Analyze error message and return helpful hint"""
        error_type = error_msg.split(':')[0] if ':' in error_msg else error_msg
        
        if error_type in self.common_errors:
            return self.common_errors[error_type]
        
        if "unexpected EOF" in error_msg:
            return "You might be missing a closing parenthesis or quote."
        
        if "invalid syntax" in error_msg:
            return "Check for missing operators or incorrect punctuation."
        
        return "Review your code for typos or logical errors."


class GameLevel:
    """Represents a challenge level in the game system"""
    def __init__(self, level_id: int, title: str, description: str, 
                 task: str, solution: str, hint: str, xp_reward: int,
                 test_cases: List[Dict]):
        self.level_id = level_id
        self.title = title
        self.description = description
        self.task = task
        self.solution = solution
        self.hint = hint
        self.xp_reward = xp_reward
        self.test_cases = test_cases
    
    def check_solution(self, user_code: str) -> Dict:
        """Run user code against test cases"""
        runner = CodeRunner()
        results = []
        passed = 0
        
        for test in self.test_cases:
            # Inject test input into code
            test_code = user_code + "\n" + test.get("setup", "")
            
            result = runner.run(test_code)
            expected = test.get("expected_output", "").strip()
            actual = result["output"].strip()
            
            if result["success"] and actual == expected:
                passed += 1
                results.append({"passed": True, "expected": expected, "actual": actual})
            else:
                results.append({
                    "passed": False, 
                    "expected": expected, 
                    "actual": actual if result["success"] else result["error"]
                })
        
        return {
            "all_passed": passed == len(self.test_cases),
            "passed": passed,
            "total": len(self.test_cases),
            "results": results
        }


class ProgressTracker:
    """Tracks user progress and gamification"""
    def __init__(self):
        self.data_manager = DataManager()
        self.progress_file = "progress.json"
    
    def get_progress(self, user_id: str) -> Dict:
        data = self.data_manager.read_json(self.progress_file)
        if user_id not in data:
            default_progress = {
                "user_id": user_id,
                "completed_lessons": [],
                "completed_levels": [],
                "total_xp": 0,
                "current_level": 1,
                "streak_days": 0,
                "last_activity": datetime.now().isoformat()
            }
            data[user_id] = default_progress
            self.data_manager.write_json(self.progress_file, data)
        return data[user_id]
    
    def update_progress(self, user_id: str, updates: Dict):
        data = self.data_manager.read_json(self.progress_file)
        if user_id in data:
            data[user_id].update(updates)
            data[user_id]["last_activity"] = datetime.now().isoformat()
            self.data_manager.write_json(self.progress_file, data)
    
    def complete_lesson(self, user_id: str, lesson_id: int):
        progress = self.get_progress(user_id)
        if lesson_id not in progress["completed_lessons"]:
            progress["completed_lessons"].append(lesson_id)
            progress["total_xp"] += 50
            self.update_progress(user_id, progress)
    
    def complete_game_level(self, user_id: str, level_id: int, xp: int):
        progress = self.get_progress(user_id)
        if level_id not in progress["completed_levels"]:
            progress["completed_levels"].append(level_id)
            progress["total_xp"] += xp
            # Unlock next level
            if level_id >= progress["current_level"]:
                progress["current_level"] = level_id + 1
            self.update_progress(user_id, progress)


class GameManager:
    """Manages game levels and challenges"""
    def __init__(self):
        self.levels = self._create_levels()
    
    def _create_levels(self) -> List[GameLevel]:
        return [
            GameLevel(1, "Variable Vault", "Master the basics of storage", 
                     "Create a variable 'hero_name' with value 'PythonMaster' and print it.",
                     "hero_name = 'PythonMaster'\nprint(hero_name)",
                     "Use the assignment operator = to store the string in a variable.",
                     100,
                     [{"setup": "", "expected_output": "PythonMaster"}]),
            
            GameLevel(2, "Type Detective", "Identify data types",
                     "Create variables of type int, str, and bool. Print their types.",
                     "print(type(42))\nprint(type('hello'))\nprint(type(True))",
                     "Use type() function and print() to display the results.",
                     150,
                     [{"setup": "", "expected_output": "<class 'int'>\n<class 'str'>\n<class 'bool'>"}]),
            
            GameLevel(3, "Decision Gates", "Navigate with conditions",
                     "Check if number = 10 is greater than 5. Print 'Big' if true, else 'Small'.",
                     "number = 10\nif number > 5:\n    print('Big')\nelse:\n    print('Small')",
                     "Use an if-else statement with the > operator.",
                     200,
                     [{"setup": "", "expected_output": "Big"}]),
            
            GameLevel(4, "Loop Labyrinth", "Escape with loops",
                     "Use a for loop to print numbers 1 to 3 on separate lines.",
                     "for i in range(1, 4):\n    print(i)",
                     "range(1, 4) generates numbers 1, 2, 3.",
                     250,
                     [{"setup": "", "expected_output": "1\n2\n3"}]),
            
            GameLevel(5, "Function Forge", "Craft your first function",
                     "Define a function multiply(a, b) that returns a * b. Call it with 4 and 5.",
                     "def multiply(a, b):\n    return a * b\nprint(multiply(4, 5))",
                     "Use def to define the function, return for the result.",
                     300,
                     [{"setup": "", "expected_output": "20"}]),
            
            GameLevel(6, "List Legend", "Conquer collections",
                     "Create list [1, 2, 3], append 4, then print the list.",
                     "nums = [1, 2, 3]\nnums.append(4)\nprint(nums)",
                     "Use square brackets for the list and .append() to add.",
                     350,
                     [{"setup": "", "expected_output": "[1, 2, 3, 4]"}]),
            
            GameLevel(7, "Tuple Temple", "Immutable sanctuary",
                     "Create tuple coordinates (100, 200) and print the second element.",
                     "coords = (100, 200)\nprint(coords[1])",
                     "Tuples use parentheses. Index 1 is the second element.",
                     400,
                     [{"setup": "", "expected_output": "200"}]),
            
            GameLevel(8, "Set Sanctuary", "Unique universe",
                     "Create a set from list [1, 2, 2, 3] and print it (duplicates removed).",
                     "unique = set([1, 2, 2, 3])\nprint(unique)",
                     "set() automatically removes duplicates.",
                     450,
                     [{"setup": "", "expected_output": "{1, 2, 3}"}]),
            
            GameLevel(9, "Dictionary Dungeon", "Key-value mastery",
                     "Create dict {'level': 9}. Add 'xp': 100. Print the dict.",
                     "stats = {'level': 9}\nstats['xp'] = 100\nprint(stats)",
                     "Use curly braces for dict and square brackets to add items.",
                     500,
                     [{"setup": "", "expected_output": "{'level': 9, 'xp': 100}"}]),
            
            GameLevel(10, "Class Citadel", "Object origins",
                     "Create class Hero with attribute name='Warrior'. Create instance and print name.",
                     "class Hero:\n    def __init__(self):\n        self.name = 'Warrior'\nh = Hero()\nprint(h.name)",
                     "Define __init__ with self.name to set the attribute.",
                     600,
                     [{"setup": "", "expected_output": "Warrior"}]),
            
            GameLevel(11, "Inheritance Island", "Genetic coding",
                     "Class Animal has name. Class Dog(Animal) has breed='Lab'. Create Dog, print name and breed.",
                     "class Animal:\n    def __init__(self):\n        self.name = 'Pet'\nclass Dog(Animal):\n    def __init__(self):\n        super().__init__()\n        self.breed = 'Lab'\nd = Dog()\nprint(d.name, d.breed)",
                     "Use super().__init__() to call parent's constructor.",
                     700,
                     [{"setup": "", "expected_output": "Pet Lab"}]),
            
            GameLevel(12, "Abstract Apex", "The final challenge",
                     "Calculate area of rectangle (5 width, 10 height) using OOP principles.",
                     "class Rectangle:\n    def __init__(self, w, h):\n        self.w = w\n        self.h = h\n    def area(self):\n        return self.w * self.h\nr = Rectangle(5, 10)\nprint(r.area())",
                     "Create class with __init__ storing width/height, method area() returns w*h.",
                     1000,
                     [{"setup": "", "expected_output": "50"}])
        ]
    
    def get_level(self, level_id: int) -> Optional[GameLevel]:
        if 1 <= level_id <= len(self.levels):
            return self.levels[level_id - 1]
        return None
    
    def get_all_levels(self) -> List[GameLevel]:
        return self.levels