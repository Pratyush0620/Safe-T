package com.example.nirmandemo;


import com.google.auth.oauth2.GoogleCredentials;
import com.google.firebase.FirebaseApp;
import com.google.firebase.FirebaseOptions;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import org.springframework.boot.autoconfigure.condition.ConditionalOnResource;
import java.io.IOException;
import java.io.InputStream;

/**
 * Enterprise Firebase Configuration Class.
 * 
 * Auto-wires and registers the Google Firebase Application Bean context.
 * Utilizes Spring Boot's Conditional Resource loader {@code @ConditionalOnResource} 
 * to dynamically evaluate the presence of the credentials key file 'nirman-service.json' 
 * on the classpath. If absent, the configuration class is completely skipped at boot, 
 * ensuring a fail-safe offline local fallback experience.
 *
 * @author Safe-T Engineering Team
 */
@Configuration
@ConditionalOnResource(resources = "classpath:nirman-service.json")
public class FireBaseConfig {

    /**
     * Initializes the global, single-instance {@link FirebaseApp} context.
     * Parses the OAuth2 Google service account key stream and hooks into 
     * the remote Realtime Database instance.
     *
     * @return The initialized {@link FirebaseApp} context bean.
     * @throws IOException If the credentials file stream fails to load or parse.
     */
    @Bean
    public FirebaseApp initializeFirebase() throws IOException {
        InputStream serviceAccount = getClass().getClassLoader().getResourceAsStream("nirman-service.json");

        if (serviceAccount == null) {
            throw new RuntimeException("Firebase service account key file not found");
        }

        FirebaseOptions options = FirebaseOptions.builder()
                .setCredentials(GoogleCredentials.fromStream(serviceAccount))
                .setDatabaseUrl("https://nirman-572e8-default-rtdb.asia-southeast1.firebasedatabase.app/")
                .build();

        return FirebaseApp.initializeApp(options);
    }
}
