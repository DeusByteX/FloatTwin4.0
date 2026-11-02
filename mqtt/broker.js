/**
 * FloatTwin 4.0 - Standalone Embedded MQTT Broker.
 * Provides high-performance local MQTT 3.1.1 / 5.0 messaging on port 1883
 * without requiring Docker or external Mosquitto services.
 */
const { createServer } = require('node:net');
const { Aedes } = require('aedes');

const PORT = parseInt(process.env.MQTT_PORT, 10) || 1883;

async function startBroker() {
    const aedes = await Aedes.createBroker();
    const server = createServer(aedes.handle);

    server.listen(PORT, '0.0.0.0', function () {
        console.log('================================================================');
        console.log(`  FloatTwin 4.0 Industrial MQTT Broker Running on port ${PORT}`);
        console.log('  Ready for Node-RED, Python Sim, and IoT Edge subscribers.');
        console.log('================================================================');
    });

    aedes.on('client', function (client) {
        if (client) console.log(`[MQTT BROKER] Client connected: ${client.id}`);
    });

    aedes.on('clientDisconnect', function (client) {
        if (client) console.log(`[MQTT BROKER] Client disconnected: ${client.id}`);
    });

    aedes.on('publish', function (packet, client) {
        if (client && packet.topic && !packet.topic.startsWith('$SYS/')) {
            // Debug if needed: console.log(`[MQTT PUB] ${client.id} -> ${packet.topic}`);
        }
    });

    server.on('error', function (err) {
        console.error('[MQTT BROKER ERROR]', err);
    });
}

startBroker().catch(err => {
    console.error('Failed to start MQTT broker:', err);
    process.exit(1);
});
