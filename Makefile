MAP = maps/easy/01_linear_path.txt

run:
	python3 main.py ${MAP}

install:
	@echo "\033[31mDeleting old map folder :(\033[0m"
	@rm -rf maps
	@echo "\033[33mDownloading the new map folder ;(\033[0m"
	@wget https://cdn.intra.42.fr/document/document/53960/maps.tar.gz
	@tar -xzf maps.tar.gz
	@rm -rf maps.tar.gz
	@echo "\033[32mDownload completed :)\033[0m"
	pip install arcade flake8 mypy rich

debug:
	python3 -m pdb main.py

clean:
	@rm -rf __pycache__ .mypy_cache

lint:
	flake8 .
	mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	flake8 .
	mypy . --strict

.PHONY: install run debug clean lint lint-strict
