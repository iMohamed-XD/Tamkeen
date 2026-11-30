from ultralytics import YOLO

def main():
    for name, data in [("A", r"C:\Tamkeen\9-DL_project\dataset\data.yaml"),
                        ("B", r"C:\Tamkeen\9-DL_project\dataset_B\data.yaml")]:
        YOLO("yolo26n.pt").train(data=data, epochs=50, imgsz=640, batch=16,
                                patience=10, seed=0, cache="ram", name=name)

if __name__ == "__main__":
    main()