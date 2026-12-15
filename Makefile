.PHONY: report clean-report up down test

report:
	docker run --rm --platform linux/amd64 -v "$(CURDIR)/report:/data" -w /data pandoc/latex:latest \
		relatorio.md -o relatorio.pdf \
		--from=markdown \
		--toc \
		-V geometry:margin=2.5cm \
		-V lang=pt \
		-V colorlinks=true

clean-report:
	rm -f report/relatorio.pdf

up:
	docker compose up -d --build

down:
	docker compose down

test:
	docker compose exec backend pytest -v
