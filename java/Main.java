import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

public class Main {
    record Order(String id, String room, int start, int shoot, int reset,
                 int edit, int frames, int copies, int due) {
        static Order parse(String line) {
            String[] v = line.split(",");
            int[] n = Arrays.stream(v, 2, 9).mapToInt(Integer::parseInt).toArray();
            return new Order(v[0], v[1], n[0], n[1], n[2], n[3], n[4], n[5], n[6]);
        }
    }

    record Slot(int start, int end) {
        boolean overlaps(Slot other) {
            return start < other.end && other.start < end;
        }
    }

    interface Resource {
        Slot propose(int start, int length);
        void reserve(Slot slot);
    }

    static class Calendar implements Resource {
        private final List<Slot> booked = new ArrayList<>();

        public Slot propose(int start, int length) {
            Slot next = new Slot(start, start + length);
            for (Slot used : booked) {
                if (next.end <= used.start) break;
                if (next.overlaps(used)) next = new Slot(used.end, used.end + length);
            }
            return next;
        }

        public void reserve(Slot slot) {
            int index = Collections.binarySearch(booked, slot, Comparator.comparingInt(Slot::start));
            if (index >= 0) throw new IllegalStateException("Duplicate booking");
            booked.add(-index - 1, slot);
        }
    }

    static final class Room extends Calendar {
        @Override public Slot propose(int start, int length) {
            Slot slot = super.propose(start, length);
            return slot.start == start ? slot : null;
        }
    }

    static final class Studio {
        private final Map<String, Room> rooms = new HashMap<>();
        private final Resource editor = new Calendar();
        private final Resource printer = new Calendar();

        String book(Order o) {
            int shot = o.start + o.shoot;
            if (o.start < 540 || shot + o.reset > 1200) return o.id + ",HOURS,,,,,";
            Room room = rooms.computeIfAbsent(o.room, key -> new Room());
            Slot session = room.propose(o.start, o.shoot + o.reset);
            if (session == null) return o.id + ",BUSY,,,,,";
            Slot edit = editor.propose(shot, o.edit * o.frames);
            Slot print = o.copies == 0 ? null : printer.propose(edit.end, 3 * o.copies);
            int ready = print == null ? edit.end : print.end;
            if (ready > o.due) return o.id + ",LATE,,,,,";
            room.reserve(session);
            editor.reserve(edit);
            if (print != null) printer.reserve(print);
            return String.join(",", o.id, "OK", String.valueOf(session.end),
                    String.valueOf(edit.start), String.valueOf(edit.end),
                    print == null ? "" : String.valueOf(print.start), String.valueOf(ready));
        }
    }

    public static void main(String[] args) throws IOException {
        Studio studio = new Studio();
        try (BufferedReader input = Files.newBufferedReader(Path.of(args[0]), StandardCharsets.UTF_8);
             BufferedWriter out = Files.newBufferedWriter(Path.of(args[1]), StandardCharsets.UTF_8)) {
            out.write("id,status,room_end,edit_start,edit_end,print_start,ready");
            out.newLine();
            String line;
            while ((line = input.readLine()) != null) {
                out.write(studio.book(Order.parse(line)));
                out.newLine();
            }
        }
    }
}
