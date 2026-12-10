-- MariaDB에 연결한 관리자가 실행한다. 기존 DB/테이블/데이터를 삭제하지 않는다.
CREATE DATABASE IF NOT EXISTS wmm CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE wmm;

CREATE TABLE IF NOT EXISTS compatibility_results (
    pillar_a TINYINT UNSIGNED NOT NULL,
    pillar_b TINYINT UNSIGNED NOT NULL,
    score DECIMAL(5,2) NOT NULL,
    message VARCHAR(120) NOT NULL,
    rule_version VARCHAR(64) NOT NULL,
    model_revision VARCHAR(128) NOT NULL,
    approved BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (pillar_a, pillar_b),
    CONSTRAINT valid_pair CHECK (pillar_a <= pillar_b AND pillar_b < 60),
    CONSTRAINT valid_score CHECK (score BETWEEN 0 AND 100),
    CONSTRAINT nonempty_message CHECK (CHAR_LENGTH(TRIM(message)) > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
