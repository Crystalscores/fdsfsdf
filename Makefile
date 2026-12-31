# Единая точка входа: то же, что выполняет CI (GitHub Actions / GitLab)
.PHONY: lint test validate cpp ci release clean

lint:
	cd game && ruff check src/game_data scripts assets/blender
	find game -name "*.py" ! -path "*__pycache__*" -print0 | xargs -0 -n1 python -m py_compile

test:
	cd game && python src/game_data/test_game.py
	cd game && PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -p no:cacheprovider src/game_data/test_game.py -q --maxfail=1

validate:
	python scripts/validate_datatables.py
	cd game && python scripts/export_datatables.py
	git diff --quiet -- game/unreal_datatables || (echo "ERROR: unreal_datatables устарели — закоммитьте экспорт"; exit 1)

cpp:
	python scripts/check_ue_cpp.py game/src/engine/cpp

ci: lint test validate cpp

release: ci
	@echo "Гейты пройдены. Для публикации релиза: git tag v1.0.0 && git push origin v1.0.0"

clean:
	find . -name __pycache__ -type d -exec rm -rf {} + ; rm -rf dist .pytest_cache
