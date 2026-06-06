import random

_QUOTES: list[tuple[str, str]] = [
    ("Talk is cheap. Show me the code.", "Linus Torvalds"),
    ("First, solve the problem. Then, write the code.", "John Johnson"),
    ("Make it work, make it right, make it fast.", "Kent Beck"),
    ("Clean code always looks like it was written by someone who cares.", "Robert C. Martin"),
    ("The best code is no code at all.", "Jeff Atwood"),
    ("Code is read more often than it is written.", "Guido van Rossum"),
    ("Debugging is twice as hard as writing the code in the first place.", "Brian Kernighan"),
    ("Programs must be written for people to read.", "Abelson & Sussman"),
    ("Simplicity is the soul of efficiency.", "Austin Freeman"),
    ("Bad programmers worry about the code. Good programmers worry about data structures.", "Linus Torvalds"),
    ("The most dangerous phrase is: we have always done it this way.", "Grace Hopper"),
    ("One man's crappy software is another man's full-time job.", "Jessica Gaston"),
    ("Any fool can write code a computer can understand. Good programmers write code humans understand.", "Martin Fowler"),
    ("The function of good software is to make the complex appear simple.", "Grady Booch"),
    ("Walking on water and developing software from a spec are easy if both are frozen.", "Edward Berard"),
    ("Ship it and iterate. Perfect is the enemy of shipped.", "Voltaire / Dev culture"),
    ("Code never lies. Comments sometimes do.", "Ron Jeffries"),
    ("Before software can be reusable it first has to be usable.", "Ralph Johnson"),
    ("Good code is its own best documentation.", "Steve McConnell"),
    ("Measuring programming progress by lines of code is like measuring aircraft progress by weight.", "Bill Gates"),
    ("It is not enough for code to work.", "Robert C. Martin"),
    ("Always code as if the guy who ends up maintaining your code will be a violent psychopath.", "John Woods"),
    ("Don't comment bad code — rewrite it.", "Brian Kernighan"),
    ("Premature optimization is the root of all evil.", "Donald Knuth"),
    ("The best way to predict the future is to implement it.", "David Heinemeier Hansson"),
]


def get_random_quote() -> tuple[str, str]:
    """Returns (quote, author)."""
    return random.choice(_QUOTES)


def get_all_quotes() -> list[tuple[str, str]]:
    return list(_QUOTES)
