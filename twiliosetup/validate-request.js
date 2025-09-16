const crypto = require('crypto');

function validateRequest(authToken, twilioSignature, requestURL, params) {
    // Reconstruct the URL
    let url = requestURL;
    if (params) {
        url = url + '?' + Object.keys(params)
            .sort()
            .map(key => `${key}=${params[key]}`)
            .join('&');
    }

    const hmac = crypto.createHmac('sha256', authToken);
    hmac.update(url);
    const expectedSignature = hmac.digest('base64');

    return twilioSignature === expectedSignature;
}

module.exports = { validateRequest };