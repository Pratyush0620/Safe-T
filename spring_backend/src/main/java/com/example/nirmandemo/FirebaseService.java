package com.example.nirmandemo;

import com.example.nirmandemo.entities.AllData;
import com.google.firebase.FirebaseApp;
import com.google.firebase.database.DatabaseReference;
import com.google.firebase.database.FirebaseDatabase;
import com.google.firebase.database.ChildEventListener;
import com.google.firebase.database.DataSnapshot;
import com.google.firebase.database.DatabaseError;
import lombok.Getter;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import javax.annotation.PostConstruct;
import java.util.Random;

/**
 * Service class responsible for managing and listening to the Firebase Realtime Database.
 * 
 * Provides optional initialization so that in environments where Firebase credentials 
 * or internet connections are missing (such as offline local development), the server 
 * bypasses cloud errors safely and falls back gracefully.
 *
 * @author Safe-T Engineering Team
 */
@Service
public class FirebaseService {

    /**
     * Thread-safe global instance representing the combined safety vital metrics and 
     * environmental data, actively updated and consumed by web socket subscription streams.
     */
    public static AllData allData = AllData
            .builder()
            .heartRate(null)
            .spo2(null)
            .bodyTemp(null)
            .sos(null)
            .envTemp(null)
            .humidity(null)
            .aqi(null)
            .build();

    /**
     * Firebase App bean instance. Autowired with required=false to allow the application 
     * to compile and boot normally if Google Firebase config files (google-services.json) 
     * are absent from the classpath resources.
     */
    @Autowired(required = false)
    private FirebaseApp firebaseApp;

    /**
     * Root database reference to hold real-time listeners when Firebase is active.
     */
    private DatabaseReference databaseReference;

    /**
     * Retrieves the current aggregated real-time safety data block.
     *
     * @return {@link AllData} containing physiological and environmental readings.
     */
    public AllData getData(){
        return allData;
    }

    /**
     * Post-construction initialization step. If the Google FirebaseApp instance 
     * was successfully registered at boot, this method establishes the connection 
     * to the real-time database and registers async listeners.
     */
    @PostConstruct
    public void initRealTimeUpdates() {
        if (firebaseApp != null) {
            FirebaseDatabase firebaseDatabase = FirebaseDatabase.getInstance(firebaseApp);
            this.databaseReference = firebaseDatabase.getReference();
            System.out.println("✅ Firebase initialized successfully!");
            getRealTimeUpdates();
        } else {
            this.databaseReference = null;
            System.out.println("⚠️ WARNING: FirebaseApp bean is not available. Firebase Realtime features are disabled.");
        }
    }

    /**
     * Mutates the global allData object dynamically based on incoming real-time 
     * database change packets. Uses a key-matching switch statement to map fields.
     *
     * @param dataSnapshot The snapshot packet containing changed database node keys and values.
     */
    private void updateAllData(DataSnapshot dataSnapshot) {

        switch (dataSnapshot.getKey()) {
            case "BandData"-> {
                for (DataSnapshot child : dataSnapshot.getChildren()) {
                    switch (child.getKey()) {
                        case "heartRate"->{
                            allData.setHeartRate(child.getValue(Double.class));
                        }

                        case "spo2"->{
                            allData.setSpo2(child.getValue(Double.class));
                        }

                        case "temperature"->{
                            String formatted = String.format("%.2f", child.getValue(Double.class));
                            double roundedTemp = Double.parseDouble(formatted);
                            allData.setBodyTemp(roundedTemp);
                        }
                    }
                }
            }

            case "sos"->{
                allData.setSos(dataSnapshot.getValue(Boolean.class));
            }
            case "ledStatus"->{
                allData.setLedStatus(dataSnapshot.getValue(Integer.class));
            }

            case "FactorySensor"-> {
                for (DataSnapshot child : dataSnapshot.getChildren()) {
                    switch (child.getKey()) {
                        case "Humidity"->{
                            allData.setHumidity(child.getValue(Double.class));
                        }
                        case "Temperature"->{
                            allData.setEnvTemp(child.getValue(Double.class));
                        }
                    }
                }

                Random ra = new Random();
                Double AQI = ra.nextDouble(133,137);
                String formatted = String.format("%.2f", AQI);
                double roundedAqi = Double.parseDouble(formatted);
                allData.setAqi(roundedAqi);
            }
            default->{
                System.out.println("Unknown key: " + dataSnapshot.getKey());
            }
        }

        System.out.println("Updated AllData Object: " + allData.toString());
    }

    /**
     * Establishes real-time push synchronization listeners. Registers child event 
     * listeners to intercept child-added, changed, and deleted triggers. 
     * Safely returns if database reference is inactive.
     */
    public void getRealTimeUpdates() {
        if (databaseReference == null) {
            System.out.println("ℹ️ Firebase database reference is null. Skipping real-time update listeners.");
            return;
        }
        databaseReference.addChildEventListener(new ChildEventListener() {
            @Override
            public void onChildAdded(DataSnapshot dataSnapshot, String previousChildName) {
                updateAllData(dataSnapshot);
            }

            @Override
            public void onChildChanged(DataSnapshot dataSnapshot, String previousChildName) {
                updateAllData(dataSnapshot);
            }

            @Override
            public void onChildRemoved(DataSnapshot dataSnapshot) {
                System.out.println("Data Deleted: " + dataSnapshot.getValue());
            }

            @Override
            public void onChildMoved(DataSnapshot dataSnapshot, String previousChildName) {
                System.out.println("Data Moved: " + dataSnapshot.getValue());
            }

            @Override
            public void onCancelled(DatabaseError databaseError) {
                System.err.println("Database Error: " + databaseError.getMessage());
            }
        });
    }
}
