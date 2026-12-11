# Lệnh thường dùng. Mặc định dùng gói demo công khai.
# Gói thật (không công khai): make eval PACK=packs/thanh-loc-than-tam-2026-09/pack.yaml BANK=data/private/question_bank_v0.jsonl RUN=<tên>
PY ?= python3
PACK ?= packs/demo-ngu-ngon/pack.yaml
BANK ?= data/public/demo_questions.jsonl
RUN ?= baseline_v0

.PHONY: install validate check-bank eval eval-demo bench serve test

install:
	$(PY) -m pip install -r requirements.txt

validate:
	$(PY) scripts/validate_pack.py $(PACK)

check-bank:
	$(PY) scripts/check_question_bank.py $(BANK)

eval:
	$(PY) scripts/evaluate.py --pack $(PACK) --bank $(BANK) --run $(RUN)

eval-demo:   ## tái lập E6 trên gói và bộ câu công khai
	$(PY) scripts/evaluate.py --pack packs/demo-ngu-ngon/pack.yaml --bank data/public/demo_questions.jsonl --run E6_demo_v1 --opt skip_todo=true

bench:
	$(PY) scripts/bench_http.py --pack packs/demo-ngu-ngon/pack.yaml --n 50 --run latency_http --opt skip_todo=true

serve:
	$(PY) app/server.py --pack $(PACK) --opt skip_todo=true

test:
	$(PY) -m unittest discover -s tests -v
