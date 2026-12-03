/**
 * Standard utility and helper functions for BigQuery Dataform pipelines
 */

/**
 * Generate standard audit metadata columns
 * @returns {string} SQL select fragment for audit timestamps
 */
function auditColumns() {
  return `
    CURRENT_TIMESTAMP() AS metadata_loaded_at,
    SESSION_USER() AS metadata_loaded_by
  `;
}

/**
 * Clean and standardize string field: trims whitespace and preserves casing
 * @param {string} col - Column name
 * @returns {string} SQL expression
 */
function cleanString(col) {
  return `NULLIF(TRIM(${col}), '')`;
}

module.exports = {
  auditColumns,
  cleanString,
};

