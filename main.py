from parsing import error
from parsing import Parser
from scheduler import Simulator
from visualize import visualize
import sys

if __name__ == "__main__":
    if len(sys.argv) != 2:
        error("Usage: python3 main.py map_file_path")

    try:
        graph = Parser.parse_file(sys.argv[1])
    except FileNotFoundError:
        error("please provide a valid file path")

    turns = Simulator(graph).run_simulation()
    print("total turns:", len(turns))
    visualize(graph, turns)
