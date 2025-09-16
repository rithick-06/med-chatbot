const axios = require('axios');
const { validateRequest } = require('./validate-request'); // Adjust path if needed
const express = require('express');
const twilio = require('twilio');
const app = express();

// Get FastAPI URL from environment variable, with a default for local development
const FASTAPI_URL = process.env.FASTAPI_URL || 'http://localhost:8000/rag_query';

app.use(express.urlencoded({ extended: false })); // Parse URL-encoded bodies

app.post('/', async (req, res) => {
    const twilioSignature = req.header('X-Twilio-Signature');
    const requestURL = 'http://' + req.headers.host + req.url; // Full URL
    const params = req.body;

    if (process.env.TWILIO_AUTH_TOKEN && !validateRequest(process.env.TWILIO_AUTH_TOKEN, twilioSignature, requestURL, params)) {
         return res.status(403).send('Twilio signature validation failed.');
    }

    const incomingMessage = req.body.Body;
    const fromNumber = req.body.From;

    // Log the incoming message
    console.log(`Received message from ${fromNumber}: ${incomingMessage}`);

    try {
        // Call FastAPI endpoint
        const fastApiResponse = await axios.post(
            FASTAPI_URL,
            { Body: incomingMessage },
            { headers: { 'Content-Type': 'application/json' } }
        );
        console.log('FastAPI response:', fastApiResponse.data);

        const ragAnswer = fastApiResponse.data.answer;

        // Log outgoing answer
        console.log(`Responding with: ${ragAnswer}`);

        const twiml = new twilio.twiml.MessagingResponse();
        twiml.message(ragAnswer);

        res.type('text/xml');
        res.send(twiml.toString());

    } catch (error) {
        console.error('Error calling FastAPI:', error.message);
        res.status(500).send("Failed to get response from FastAPI");
     }
});

// Optional: Health check endpoint
app.get('/health', (req, res) => {
    res.json({ status: 'ok', message: 'Node webhook is running' });
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
    console.log(`Twilio Node server listening on port ${PORT}`);
});