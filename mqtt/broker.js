/**
 * FloatTwin 4.0 - Standalone Embedded MQTT Broker.
 * Provides high-performance local MQTT 3.1.1 / 5.0 messaging on port 1883
 * without requiring Docker or external Mosquitto services.
 */
const net = require('net');
const { Aedes } = require('aedes');

const aedes = new Aedes();
const server = net.createServer(aedes.handle.bind(aedes));
const PORT = process.env.MQTT_PORT || 1883;

server.listen(PORT, function () {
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
        // Log telemetry topics without spamming
        // console.log(`[MQTT PUB] ${client.id} -> ${packet.topic}`);
    }
});
