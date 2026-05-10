.PHONY: install app test clean index

install:
	pip install -r requirements.txt

app:
	python app.py

test:
	pytest tests/ -v

index:
	python -c "from src.knowledge.runbook_index import RunbookIndex; idx = RunbookIndex(); idx.build_from_samples(); print('Indexed', idx.doc_count, 'docs')"

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	rm -rf indexes/ 2>/dev/null || true
