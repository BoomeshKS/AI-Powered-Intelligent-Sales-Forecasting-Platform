-- Original schema before workspace ownership and probability migration.
CREATE TABLE leads (
    lead_id INTEGER NOT NULL,
    company_name VARCHAR(200) NOT NULL,
    industry VARCHAR(120),
    contact_name VARCHAR(120),
    contact_title VARCHAR(120),
    email VARCHAR(200),
    phone VARCHAR(50),
    website VARCHAR(200),
    company_size VARCHAR(50),
    annual_revenue VARCHAR(60),
    location VARCHAR(120),
    funding_stage VARCHAR(50),
    tech_stack JSON,
    notes TEXT,
    lead_status VARCHAR(30),
    created_at DATETIME,
    updated_at DATETIME,
    PRIMARY KEY (lead_id)
);

CREATE TABLE company_insights (
    insight_id INTEGER NOT NULL,
    lead_id INTEGER NOT NULL,
    business_needs JSON,
    opportunities JSON,
    industry_analysis TEXT,
    highlights JSON,
    source VARCHAR(20),
    generated_at DATETIME,
    PRIMARY KEY (insight_id),
    FOREIGN KEY(lead_id) REFERENCES leads (lead_id)
);

CREATE TABLE lead_scores (
    score_id INTEGER NOT NULL,
    lead_id INTEGER NOT NULL,
    lead_score INTEGER NOT NULL,
    conversion_probability FLOAT NOT NULL,
    priority_level VARCHAR(10),
    factors JSON,
    generated_at DATETIME,
    PRIMARY KEY (score_id),
    FOREIGN KEY(lead_id) REFERENCES leads (lead_id)
);

CREATE INDEX ix_company_insights_lead_id ON company_insights (lead_id);
CREATE INDEX ix_lead_scores_lead_id ON lead_scores (lead_id);
CREATE INDEX ix_leads_company_name ON leads (company_name);
CREATE INDEX ix_leads_lead_id ON leads (lead_id);
CREATE INDEX ix_leads_lead_status ON leads (lead_status);

-- Synthetic rows exercise ID preservation and the legacy 0–100 probability scale.
INSERT INTO leads (lead_id, company_name, lead_status, created_at, updated_at) VALUES
    (1, 'Example Analytics', 'New', '2024-01-01', '2024-01-01'),
    (2, 'Example Design', 'Contacted', '2024-01-02', '2024-01-02'),
    (4, 'Example Logistics', 'Qualified', '2024-01-03', '2024-01-03'),
    (7, 'Example Supply', 'Proposal', '2024-01-04', '2024-01-04');

INSERT INTO company_insights (insight_id, lead_id, business_needs, source, generated_at)
VALUES (1, 4, '["Reporting"]', 'rules', '2024-01-05');

INSERT INTO lead_scores (score_id, lead_id, lead_score, conversion_probability, generated_at)
VALUES (1, 4, 82, 72.5, '2024-01-05');
