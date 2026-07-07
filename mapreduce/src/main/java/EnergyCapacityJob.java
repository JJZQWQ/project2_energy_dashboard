import java.io.IOException;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;

public class EnergyCapacityJob {
    public static class EnergyCapacityMapper extends Mapper<Object, Text, Text, Text> {
        private final Text outKey = new Text();
        private final Text outValue = new Text();

        @Override
        protected void map(Object key, Text value, Context context) throws IOException, InterruptedException {
            CsvUtils.BatteryRecord record = CsvUtils.parseBattery(value.toString());
            if (record == null) {
                return;
            }
            outKey.set(record.hour);
            outValue.set(record.availableEnergy + "," + record.availableCapacity);
            context.write(outKey, outValue);
        }
    }

    public static class EnergyCapacityReducer extends Reducer<Text, Text, Text, Text> {
        private final Text outValue = new Text();

        @Override
        protected void reduce(Text key, Iterable<Text> values, Context context) throws IOException, InterruptedException {
            double energySum = 0;
            double capacitySum = 0;
            int count = 0;
            for (Text value : values) {
                String[] parts = value.toString().split(",");
                if (parts.length != 2) {
                    continue;
                }
                energySum += Double.parseDouble(parts[0]);
                capacitySum += Double.parseDouble(parts[1]);
                count++;
            }
            if (count > 0) {
                outValue.set(CsvUtils.format2(energySum) + "\t" + CsvUtils.format2(capacitySum) + "\t" + count);
                context.write(key, outValue);
            }
        }
    }

    public static void main(String[] args) throws Exception {
        if (!JobOutputs.isValidArgs(args)) {
            System.err.println(JobOutputs.usage("EnergyCapacityJob"));
            System.exit(2);
        }
        Job job = Job.getInstance(new Configuration(), "energy capacity statistics");
        job.setJarByClass(EnergyCapacityJob.class);
        job.setMapperClass(EnergyCapacityMapper.class);
        job.setReducerClass(EnergyCapacityReducer.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(Text.class);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        JobOutputs.configure(job, args, "t_energy_capacity", "record_hour", "total_available_energy", "total_available_capacity", "record_count");
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}

