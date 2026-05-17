package com.example.nirmandemo;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Rest Controller exposed for Firebase diagnostic and manually triggered listeners.
 * 
 * Maps HTTP requests to verify real-time connection status and manually trigger
 * the child event listeners when troubleshooting.
 *
 * @author Safe-T Engineering Team
 */
@RestController
@RequestMapping("/firebase")
public class FirebaseController {

    /**
     * Autowired storage listener service engine.
     */
    private final FirebaseService firebaseService;

    /**
     * Standard dependency injection constructor.
     *
     * @param firebaseService The initialized {@link FirebaseService} bean context.
     */
    public FirebaseController(FirebaseService firebaseService) {
        this.firebaseService = firebaseService;
    }

    /**
     * HTTP GET Endpoint mapping to manually start/assert the asynchronous 
     * real-time child listener routines.
     *
     * @return String feedback representing trigger initialization status.
     */
    @GetMapping("/realtime")
    public String startListening() {
        firebaseService.getRealTimeUpdates();
        return "real-time updates coming...";
    }
}
