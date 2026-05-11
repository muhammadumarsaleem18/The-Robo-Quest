The Robo Quest

The Robo Quest is a grid-based algorithm visualization game built with Python and Pygame. The project combines interactive gameplay with classic pathfinding and optimization concepts to demonstrate how different algorithms solve the same problem.

The core idea is simple: a robot must travel from the top-left corner of a grid to the bottom-right corner while collecting as many coins as possible. The robot can only move right or down, making the project a practical implementation of Dynamic Programming and Greedy Algorithms.

This project was built to explore algorithm visualization, game development, and problem-solving through an interactive experience.

Features
Interactive grid-based gameplay
Dynamic Programming visualization
Greedy Algorithm simulation
Optimal path generation
Coin collection mechanics
Smooth animations and transitions
Multiple challenge levels
Random board generation
Path comparison system
Replay functionality
Performance statistics and analysis
Modern user interface using Pygame
Algorithms Implemented
Dynamic Programming

The Dynamic Programming solution calculates the optimal path by storing the best possible result for each cell in the grid.

dp[i][j] = max(dp[i-1][j], dp[i][j-1]) + board[i][j]
Complexity
Time Complexity: O(n × m)
Space Complexity: O(n × m)
Greedy Algorithm

The Greedy approach selects the locally best move at every step without evaluating the complete future path.

Complexity:
Time Complexity: O(n + m)
Space Complexity: O(n + m)

Technologies Used:
Python
Pygame
NumPy

Installation:
Clone the Repository
git clone https://github.com/your-username/the-robo-quest.git
Navigate to the Project Directory
cd the-robo-quest
Install Dependencies
pip install pygame numpy
Run the Game
python main.py
Controls
Key	Action
Arrow Keys	Move Robot
W A S D	Alternative Controls
R	Restart
ESC	Exit Game
Project Structure
The-Robo-Quest/
│
├── main.py
├── assets/
│   ├── sounds/
│   ├── images/
│
├── screenshots/
├── README.md
└── requirements.txt
Screenshots

Recommended screenshots for the repository:



This project helped strengthen my understanding of:

Dynamic Programming
Greedy Algorithms
Pathfinding problems
Algorithm visualization
Game development with Pygame
Animation systems
Event handling and UI design
Future Improvements




Author:
Muhammad Umar Saleem

License:
This project is open for learning and personal use.
