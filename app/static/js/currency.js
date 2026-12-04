/**
 * Format amounts in Indian Rupees (INR)
 * @param {number} amount - The amount to format
 * @returns {string} Formatted amount with ₹ prefix
 */
function formatINR(amount) {
    return '₹' + parseFloat(amount).toFixed(2);
}

/**
 * Format integer amounts in Indian Rupees
 * @param {number} amount - The amount to format
 * @returns {string} Formatted amount with ₹ prefix
 */
function formatINRInt(amount) {
    return '₹' + parseInt(amount).toFixed(0);
}
