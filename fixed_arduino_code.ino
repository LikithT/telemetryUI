#include <Wire.h>
#include <esp_now.h>
#include <WiFi.h>
#include <FastLED.h>
#include <INA226_WE.h>   

INA226_WE ina226_fc = INA226_WE(0x44);
INA226_WE ina226_batt = INA226_WE(0x41);

// Input/Output Pins //
#define solenoidRelayPin 7
#define fuelCellRelayPin 21
#define activity 37
#define fan 4

// PWM configuration
const int fanPwmChannel = 0;  // PWM channel for the fan (0-15 on ESP32)
const int fanPwmFrequency = 1000;  // Frequency in Hz (1 kHz is good for fans)
const int fanPwmResolution = 8;  // Resolution in bits (8 bits for 0-255 duty cycle range)

// Intervaled logic variables //
// Solenoid
unsigned long purgeInterval = 60000; // 1 minute in milliseconds
unsigned long purgeDuration = 100;   // 100ms purge duration
unsigned long lastPurge = 0;
bool purging = false;

// Fuel Cell
unsigned long shortInterval = 60000; // 1 minute in milliseconds  
unsigned long shortDuration = 100;   // 100ms short duration
unsigned long lastShort = 0;
bool shorting = false;

// Current/Voltage Sens Averaging
unsigned long sensInterval = 1000;   // 1 second averaging interval
unsigned long lastSens = 0;
unsigned int sensCount = 0;

// Sensor Readings //
float battVoltage = 0;
float fuelVoltage_one = 0;
float fuelVoltage_two = 0;
float battCurrent = 0;
float fcCurrent = 0;

// Averaging Sensor Readings //
float avg_battVoltage = 0;
float avg_battCurrent = 0;
float avg_fcVoltage = 0;
float avg_fcCurrent = 0;

// ESP-NOW //
// ESP-NOW Communication Channel 0-14
#define CHANNEL 1

// Variable to have a key in the receive callback
unsigned int key = 1892283;

// Variables to slow sending the data
unsigned long previousMillis = 0;
const long interval = 1000; // Send data every 1 second

// Mac address for peer, 0xFF all for universal peer, as long as channel matches
uint8_t receiverMac[] = {0x40, 0x22, 0xD8, 0x05, 0x59, 0x40};

// add peer (receiver ESP32)
esp_now_peer_info_t peerInfo;

// structure to store variables
typedef struct variables {
  unsigned int purgeInterval;
  unsigned int purgeDuration;
  unsigned int shortInterval;
  unsigned int shortDuration;
  float battVoltage;
  float fuelVoltage_one;
  float fuelVoltage_two;
  float battCurrent;
  float fcCurrent;
  unsigned int key;
} variables;

// create global variable of type variables
variables myData;
variables receivedData;

// Send Callback function, called when data is sent
void OnDataSent(const uint8_t *mac_addr, esp_now_send_status_t status) {
  Serial.print("\r\nLast Pack Send Status: \t");
  Serial.println(status == ESP_NOW_SEND_SUCCESS ? "Delivery Success" : "Delivery Fail");
  Serial.println("Data Sent: ");
  Serial.print("Battery Voltage: ");
  Serial.print(myData.battVoltage);
  Serial.print("V  Fuel Cell One: ");
  Serial.print(myData.fuelVoltage_one);
  Serial.print("V  Fuel Cell Two: ");
  Serial.print(myData.fuelVoltage_two);
  Serial.println("V");
  Serial.print("Battery Current: ");
  Serial.print(myData.battCurrent);
  Serial.print("A  Fuel Cell Current: ");
  Serial.print(myData.fcCurrent);
  Serial.println("A");
  Serial.println("");
  
  // Also print in CSV format for easy parsing
  Serial.print("CSV: ");
  Serial.print(myData.battVoltage);
  Serial.print(",");
  Serial.print(myData.fuelVoltage_one);
  Serial.print(",");
  Serial.print(myData.fcCurrent);
  Serial.print(",");
  Serial.println(myData.fuelVoltage_one * myData.fcCurrent); // Power calculation
}

// Callback for data received
void OnDataRecv(const uint8_t *mac_addr, const uint8_t *data, int len) {
  // Check if we received the expected amount of data
  if (len != sizeof(variables)) {
    Serial.println("Received data size mismatch");
    return;
  }
  
  // Copy received data to temp variable
  variables tempData;
  memcpy(&tempData, data, sizeof(tempData));
  
  // Check if the key is correct
  if (tempData.key == key) {
    // Copy to global received data variable
    receivedData = tempData;
    
    Serial.print("Data Received: ");
    Serial.println(len);
    Serial.print("Purge Interval: ");
    Serial.print(receivedData.purgeInterval);
    Serial.print("ms  Purge Duration: ");
    Serial.print(receivedData.purgeDuration);
    Serial.println("ms");
    Serial.print("Short Interval: ");
    Serial.print(receivedData.shortInterval);
    Serial.print("ms  Short Duration: ");
    Serial.print(receivedData.shortDuration);
    Serial.println("ms");
    Serial.println("");
  
    // Update local values with the received values
    purgeInterval = receivedData.purgeInterval;
    purgeDuration = receivedData.purgeDuration;
    shortInterval = receivedData.shortInterval;
    shortDuration = receivedData.shortDuration;
  } else {
    Serial.print("Incorrect Key. Expected: ");
    Serial.print(key);
    Serial.print(", Received: ");
    Serial.println(tempData.key);
  }
}

void setup() {
  // Initialize Serial Monitor
  Serial.begin(115200);
  delay(1000);
  Serial.println("Fuel Cell Controller Starting...");
  Serial.println("Serial Initialized");

  // Initialize INA226's
  Wire.begin();
  delay(100);

  Serial.println("Initializing INA226 sensors...");
  
  // Initialize Fuel Cell INA226
  if (!ina226_fc.init()) {
    Serial.println("Failed to initialize Fuel Cell INA226!");
  } else {
    ina226_fc.setAverage(INA226_AVERAGE_1);
    ina226_fc.setConversionTime(INA226_CONV_TIME_8244);
    ina226_fc.setResistorRange(0.005, 16.38);
    ina226_fc.setCorrectionFactor(0.93);
    ina226_fc.waitUntilConversionCompleted();
    ina226_fc.setAlertType(INA226_BUS_OVER, 9999);  // disable alert latching
    Serial.println("Fuel Cell INA226 Initialized");
  }

  // Initialize Battery INA226
  if (!ina226_batt.init()) {
    Serial.println("Failed to initialize Battery INA226!");
  } else {
    ina226_batt.setAverage(INA226_AVERAGE_1); 
    ina226_batt.setConversionTime(INA226_CONV_TIME_8244);
    ina226_batt.setResistorRange(0.003, 27.31);
    ina226_batt.setCorrectionFactor(0.93);
    ina226_batt.waitUntilConversionCompleted();
    ina226_batt.setAlertType(INA226_BUS_OVER, 9999);  // disable alert latching
    Serial.println("Battery INA226 Initialized");
  }

  // Set pins Modes to OUTPUT
  pinMode(solenoidRelayPin, OUTPUT);
  pinMode(fuelCellRelayPin, OUTPUT);
  pinMode(activity, OUTPUT);

  // Initial pin states
  digitalWrite(solenoidRelayPin, LOW);
  digitalWrite(fuelCellRelayPin, LOW);
  digitalWrite(activity, LOW);

  // PWM setup for fan
  ledcSetup(fanPwmChannel, fanPwmFrequency, fanPwmResolution);
  ledcAttachPin(fan, fanPwmChannel);

  // Set initial fan speed (0-255)
  int initialFanSpeed = 200;  
  ledcWrite(fanPwmChannel, initialFanSpeed);
  Serial.println("Fan initialized");

  // Set ESP32 as a WiFi Station
  WiFi.mode(WIFI_STA);
  Serial.print("ESP32 MAC Address: ");
  Serial.println(WiFi.macAddress());
  
  // Initialize ESP-NOW
  if (esp_now_init() != ESP_OK) {
    Serial.println("Error initializing ESP-NOW");
    return;
  }
  Serial.println("ESP-NOW initialized");

  // Register the callback functions
  esp_now_register_send_cb(OnDataSent);
  esp_now_register_recv_cb(OnDataRecv);

  // Register Peer
  memcpy(peerInfo.peer_addr, receiverMac, 6);
  peerInfo.channel = CHANNEL;
  peerInfo.encrypt = false;

  // Add Peer
  if (esp_now_add_peer(&peerInfo) != ESP_OK){
    Serial.println("Failed to add peer");
    return;
  }
  Serial.println("Peer added successfully");
  
  // Initialize data structure
  myData.key = key;
  myData.purgeInterval = purgeInterval;
  myData.purgeDuration = purgeDuration;
  myData.shortInterval = shortInterval;
  myData.shortDuration = shortDuration;
  
  Serial.println("Setup complete!");
  Serial.println("Sending telemetry data every 1 second...");
}

void loop() {
  // Basic fuel cell controller logic
  setPurge();
  setShort();

  // Current & Voltage Sensing
  readSensors();
  
  // Average values on the sensInterval
  averageSens();

  // Send data at specified interval
  if (millis() - previousMillis >= interval) {
    previousMillis = millis();
    
    // Blink activity LED
    digitalWrite(activity, !digitalRead(activity));
    
    // Send ESP-NOW data
    esp_err_t sentData = esp_now_send(receiverMac, (uint8_t *) &myData, sizeof(myData));
    
    if (sentData != ESP_OK) {
      Serial.println("ESP-NOW sending error");
    }
  }
  
  delay(10); // Small delay to prevent overwhelming the system
}

void readSensors() {
  // Read battery sensors
  ina226_batt.readAndClearFlags();
  battVoltage = ina226_batt.getBusVoltage_V();
  battCurrent = ina226_batt.getCurrent_mA() / 1000.0 * (-1); // Convert to Amps and invert
  
  // Read fuel cell sensors  
  ina226_fc.readAndClearFlags();
  fuelVoltage_one = ina226_fc.getBusVoltage_V();
  fuelVoltage_two = fuelVoltage_one; // Same reading for both
  fcCurrent = ina226_fc.getCurrent_mA() / 1000.0 * (-1); // Convert to Amps and invert
}

void setShort() {
  // Check if it's time to start a new short cycle
  if (millis() - lastShort >= shortInterval) {
    lastShort = millis();
  }
  
  // Check if we should be shorting
  if (millis() - lastShort < shortDuration) {
    if (!shorting) {
      digitalWrite(fuelCellRelayPin, HIGH);
      shorting = true;
      Serial.println("Fuel Cell Shorting Started");
    }
  } else {
    if (shorting) {
      digitalWrite(fuelCellRelayPin, LOW);
      shorting = false;
      Serial.println("Fuel Cell Shorting Stopped");
    }
  }
}

void averageSens() {
  // Check if we're still in the averaging window
  if (millis() - lastSens < sensInterval) {
    // Add current readings to averages
    sensCount++;
    avg_battVoltage += battVoltage;
    avg_battCurrent += battCurrent;
    avg_fcVoltage += fuelVoltage_one;
    avg_fcCurrent += fcCurrent;
  } else {
    // Calculate and save averages
    if (sensCount > 0) {
      myData.battVoltage = avg_battVoltage / sensCount;
      myData.battCurrent = avg_battCurrent / sensCount;
      myData.fuelVoltage_one = avg_fcVoltage / sensCount;
      myData.fuelVoltage_two = myData.fuelVoltage_one; // Same value
      myData.fcCurrent = avg_fcCurrent / sensCount;
      
      // Update the interval values in case they were changed remotely
      myData.purgeInterval = purgeInterval;
      myData.purgeDuration = purgeDuration;
      myData.shortInterval = shortInterval;
      myData.shortDuration = shortDuration;
    }
    
    // Reset averaging variables
    sensCount = 0;
    avg_battVoltage = 0;
    avg_battCurrent = 0;
    avg_fcVoltage = 0;
    avg_fcCurrent = 0;
    lastSens = millis();
  }
}

void setPurge() {
  // Check if it's time to start a new purge cycle
  if (millis() - lastPurge >= purgeInterval) {
    lastPurge = millis();
  }
  
  // Check if we should be purging
  if (millis() - lastPurge < purgeDuration) {
    if (!purging) {
      digitalWrite(solenoidRelayPin, HIGH);
      purging = true;
      Serial.println("Solenoid Purging Started");
    }
  } else {
    if (purging) {
      digitalWrite(solenoidRelayPin, LOW);
      purging = false;
      Serial.println("Solenoid Purging Stopped");
    }
  }
}
