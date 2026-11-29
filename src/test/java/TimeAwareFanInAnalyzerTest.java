import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class TimeAwareFanInAnalyzerTest {

    // ---- The original five cases, now run by Maven ----

    @Test
    void threeDistinctSendersIsSuspicious() {
        TimeAwareFanInAnalyzer analyzer = new TimeAwareFanInAnalyzer();
        analyzer.isSuspicious(10, "A", "X");
        analyzer.isSuspicious(15, "B", "X");
        assertTrue(analyzer.isSuspicious(20, "C", "X"));
    }

    @Test
    void repeatedSenderCountsOnce() {
        TimeAwareFanInAnalyzer analyzer = new TimeAwareFanInAnalyzer();
        analyzer.recordTransfer(10, "A", "X");
        analyzer.recordTransfer(11, "A", "X");
        assertEquals(1, analyzer.recordTransfer(12, "A", "X"));
    }

    @Test
    void expiredTransfersAreNotCounted() {
        TimeAwareFanInAnalyzer analyzer = new TimeAwareFanInAnalyzer();
        analyzer.isSuspicious(10, "A", "X");
        analyzer.isSuspicious(15, "B", "X");
        assertFalse(analyzer.isSuspicious(40, "C", "X"));
    }

    @Test
    void receiversAreTrackedIndependently() {
        TimeAwareFanInAnalyzer analyzer = new TimeAwareFanInAnalyzer();
        analyzer.isSuspicious(10, "A", "X");
        analyzer.isSuspicious(11, "B", "X");
        assertFalse(analyzer.isSuspicious(12, "C", "Y"));
    }

    @Test
    void transferExactly24StepsOldHasExpired() {
        // At step 25 the window is steps 2-25, so step 1 is gone.
        TimeAwareFanInAnalyzer analyzer = new TimeAwareFanInAnalyzer();
        analyzer.isSuspicious(1, "A", "X");
        analyzer.isSuspicious(2, "B", "X");
        assertFalse(analyzer.isSuspicious(25, "C", "X"));
    }

    // ---- New cases that close gaps ----

    @Test
    void transfer23StepsOldIsStillInWindow() {
        // Other side of the boundary: step 2 is still inside at step 25.
        // Catches a bug that expires transfers one step too early.
        TimeAwareFanInAnalyzer analyzer = new TimeAwareFanInAnalyzer();
        analyzer.isSuspicious(2, "A", "X");
        analyzer.isSuspicious(3, "B", "X");
        assertTrue(analyzer.isSuspicious(25, "C", "X"));
    }

    @Test
    void senderStaysCountedWhenOnlyAnOlderTransferExpires() {
        // A's step-1 transfer expires, but A's step-20 transfer remains.
        TimeAwareFanInAnalyzer analyzer = new TimeAwareFanInAnalyzer();
        analyzer.recordTransfer(1, "A", "X");
        analyzer.recordTransfer(20, "A", "X");
        analyzer.recordTransfer(21, "B", "X");
        assertEquals(3, analyzer.recordTransfer(25, "C", "X"));
    }

    @Test
    void sameStepTransfersAreCounted() {
        // Documents that the current step is included in the window.
        TimeAwareFanInAnalyzer analyzer = new TimeAwareFanInAnalyzer();
        analyzer.isSuspicious(10, "A", "X");
        analyzer.isSuspicious(10, "B", "X");
        assertTrue(analyzer.isSuspicious(10, "C", "X"));
    }
}