.PHONY: test demo serve grafico check assets

test:
	PYTHONPATH=src python3 -m unittest discover -s tests -v

demo:
	./bin/ara497 demo

serve:
	./bin/ara497 serve

grafico:
	./bin/ara497 grafico

assets:
	python3 tools/make_assets.py

check: test demo
	./bin/ara497 grafico /tmp/ara497-grafico.svg
	diff assets/grafico.svg /tmp/ara497-grafico.svg
