class Person:
    species = "Human"
    _counter = 0

    def __init__(self, name):
        self.name = name
        self._id = Person._counter

    def get_name(self):
        return self.name

    def _validate_name(self):
        return len(self.name) > 0


class Student(Person):
    university = "KPI"

    def __init__(self, name, group):
        super().__init__(name)
        self.group = group
        self.courses = []

    def get_group(self):
        return self.group

    def add_course(self, course):
        self.courses.append(course)

    def get_name(self):
        return f"Student: {self.name}"


class Teacher(Person):
    def __init__(self, name, subject):
        super().__init__(name)
        self.subject = subject

    def get_subject(self):
        return self.subject

    def get_name(self):
        return f"Teacher: {self.name}"


class Course:
    def __init__(self, title):
        self.title = title
        self.students = []

    def add_student(self, student):
        self.students.append(student)

    def get_title(self):
        return self.title