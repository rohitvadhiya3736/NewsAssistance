from app.services.ai.ner import TickerExtractor


def test_extracts_cashtag():
    extractor = TickerExtractor()
    tickers, _ = extractor.extract("Investors are watching $AAPL closely this week.")
    assert "AAPL" in tickers


def test_extracts_company_name_from_gazetteer():
    extractor = TickerExtractor()
    tickers, companies = extractor.extract("Microsoft announced a new partnership today.")
    assert "MSFT" in tickers
    assert any("microsoft" in c.lower() for c in companies)


def test_extracts_multiple_companies():
    extractor = TickerExtractor()
    tickers, _ = extractor.extract("Tesla and Nvidia both rallied after the Fed decision.")
    assert "TSLA" in tickers
    assert "NVDA" in tickers


def test_register_company_extends_gazetteer():
    extractor = TickerExtractor()
    extractor.register_company("Snowflake", "SNOW")
    tickers, _ = extractor.extract("Snowflake reported strong cloud revenue growth.")
    assert "SNOW" in tickers


def test_no_matches_returns_empty_lists():
    extractor = TickerExtractor()
    tickers, companies = extractor.extract("The weather was sunny today in the park.")
    assert tickers == []
    assert companies == []
